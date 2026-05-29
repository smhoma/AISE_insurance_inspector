"""
Local policy rules used before a real policy database exists.
"""

from __future__ import annotations

from schemas import PolicyContext, PolicyRuleEvaluation, VisionAssessment


def build_policy_context(transcript_text: str, vision_assessments: list[VisionAssessment]) -> PolicyContext:
    text = transcript_text.lower()
    all_findings = [finding for assessment in vision_assessments for finding in assessment.findings]
    parts = {finding.part.lower() for finding in all_findings}
    damage_types = {finding.damage_type.lower() for finding in all_findings}
    evidence_text = " ".join(
        [
            text,
            " ".join(finding.evidence.lower() for finding in all_findings),
            " ".join(" ".join(finding.fraud_indicators).lower() for finding in all_findings),
        ]
    )

    rust_triggered = any(finding.pre_existing_indicators for finding in all_findings) or _contains_any(
        evidence_text,
        ["rust", "corrosion", "زنگ", "فرسود", "قدیمی", "پوسیدگی"],
    )
    vandalism_triggered = _contains_any(
        evidence_text,
        ["vandal", "key scratch", "scratch", "stolen", "missing mirror", "کلید", "خط", "دزد", "آینه"],
    )
    glass_triggered = _contains_any(
        evidence_text,
        ["windshield", "windscreen", "glass", "شیشه", "پودر"],
    ) or any(part in {"windshield", "windscreen", "glass"} for part in parts)
    unrelated_triggered = _has_unrelated_damage(text, parts, damage_types)

    rules = [
        PolicyRuleEvaluation(
            rule_id="PRE_EXISTING_RUST",
            title_en="Pre-existing rust exclusion",
            title_fa="استثنای زنگ زدگی و خسارت قدیمی",
            triggered=rust_triggered,
            effect="exclude" if rust_triggered else "allow",
            description_en=(
                "Visible rust, corrosion, or old damage is treated as pre-existing damage "
                "and should not be approved automatically."
            ),
            description_fa=(
                "زنگ زدگی، خوردگی یا آثار خسارت قدیمی به عنوان خسارت قبلی در نظر گرفته می شود "
                "و نباید به صورت خودکار تایید شود."
            ),
        ),
        PolicyRuleEvaluation(
            rule_id="VANDALISM_THEFT",
            title_en="Vandalism and theft document requirement",
            title_fa="نیاز به مدرک برای خرابکاری و سرقت",
            triggered=vandalism_triggered,
            effect="require_document" if vandalism_triggered else "allow",
            description_en=(
                "Vandalism, key scratches, stolen mirrors, or theft-related damage requires "
                "a police report or equivalent documentation."
            ),
            description_fa=(
                "خرابکاری، خط با کلید، سرقت آینه یا خسارت مرتبط با سرقت نیازمند گزارش پلیس "
                "یا مدرک معتبر است."
            ),
        ),
        PolicyRuleEvaluation(
            rule_id="GLASS_DAMAGE",
            title_en="Separate glass damage handling",
            title_fa="بررسی جداگانه خسارت شیشه",
            triggered=glass_triggered,
            effect="inspect" if glass_triggered else "allow",
            description_en=(
                "Windshield and glass breakage should be separated from body-panel damage "
                "because coverage and repair flow may differ."
            ),
            description_fa=(
                "شکستگی شیشه باید جدا از خسارت بدنه بررسی شود، چون پوشش و مسیر تعمیر آن "
                "ممکن است متفاوت باشد."
            ),
        ),
        PolicyRuleEvaluation(
            rule_id="UNRELATED_DAMAGE",
            title_en="Unrelated damage escalation",
            title_fa="ارجاع خسارت های نامرتبط",
            triggered=unrelated_triggered,
            effect="investigate" if unrelated_triggered else "allow",
            description_en=(
                "Multiple unrelated impact areas or mismatch between claimed location and "
                "visible damage requires investigation."
            ),
            description_fa=(
                "وجود چند ناحیه خسارت نامرتبط یا عدم تطابق محل ادعا شده با تصویر نیازمند "
                "بررسی بیشتر است."
            ),
        ),
    ]

    exclusions: list[str] = []
    required_documents: list[str] = []
    notes: list[str] = []

    if rust_triggered:
        exclusions.append("pre_existing_rust_or_corrosion")
    if vandalism_triggered:
        required_documents.append("police_report_or_vandalism_confirmation")
    if glass_triggered:
        notes.append("glass_damage_should_be_priced_separately")
    if unrelated_triggered:
        notes.append("claim_contains_unrelated_or_mismatched_damage")

    return PolicyContext(
        coverage_summary_en=(
            "Local demo policy: sudden accidental collision damage can be approved when "
            "the story and visual evidence match. Pre-existing rust is excluded. Vandalism "
            "or theft requires documentation. Glass damage is reviewed separately."
        ),
        coverage_summary_fa=(
            "بیمه نامه نمونه محلی: خسارت ناگهانی ناشی از تصادف در صورت تطابق روایت و تصویر "
            "قابل تایید است. زنگ زدگی و خسارت قدیمی مستثنی است. خرابکاری یا سرقت نیازمند "
            "مدرک است و خسارت شیشه جداگانه بررسی می شود."
        ),
        rules_applied=rules,
        exclusions=exclusions,
        required_documents=required_documents,
        notes=notes,
    )


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _has_unrelated_damage(transcript_text: str, parts: set[str], damage_types: set[str]) -> bool:
    claimed_rear = _contains_any(transcript_text, ["rear", "back", "trunk", "bumper", "عقب", "صندوق"])
    claimed_front = _contains_any(transcript_text, ["front", "windshield", "جلو", "شیشه"])
    claimed_side = _contains_any(transcript_text, ["side", "door", "سمت", "در "])

    visible_rear = any(token in parts for token in {"rear bumper", "trunk", "boot", "rear panel"})
    visible_front = any(token in parts for token in {"front bumper", "headlight", "hood", "windshield"})
    visible_side = any(token in parts for token in {"door", "side panel", "mirror"})

    claimed_locations = sum([claimed_rear, claimed_front, claimed_side])
    visible_locations = sum([visible_rear, visible_front, visible_side])

    if claimed_locations == 0 or visible_locations == 0:
        return False

    strong_mismatch = (
        (claimed_rear and visible_front and not visible_rear)
        or (claimed_front and visible_rear and not visible_front)
        or (claimed_side and (visible_front or visible_rear) and not visible_side)
    )
    broad_visual_damage_not_in_story = claimed_locations == 1 and visible_locations >= 3

    return strong_mismatch or broad_visual_damage_not_in_story
