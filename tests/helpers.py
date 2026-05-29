from __future__ import annotations

from types import SimpleNamespace

from schemas import DamageFinding, PolicyContext, ProcessingStatus, RepairCostRange, Severity, VisionAssessment


class FakeChatCompletions:
    def __init__(self, contents: list[str]):
        self.contents = contents
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if not self.contents:
            raise RuntimeError("No fake responses left")
        content = self.contents.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class FakeClient:
    def __init__(self, contents: list[str]):
        self.chat = SimpleNamespace(completions=FakeChatCompletions(contents))


def finding(part: str, damage_type: str, pre_existing: bool = False) -> DamageFinding:
    return DamageFinding(
        part=part,
        location="visible area",
        damage_type=damage_type,
        severity=Severity.MODERATE,
        confidence=0.8,
        repair_complexity="medium",
        estimated_cost=RepairCostRange(currency="USD", min=100, max=500, basis="test"),
        evidence="test evidence",
        pre_existing_indicators=pre_existing,
        fraud_indicators=[],
    )


def vision_with_findings(findings: list[DamageFinding]) -> VisionAssessment:
    return VisionAssessment(
        image_id="case.png",
        source_file="case.png",
        status=ProcessingStatus.SUCCEEDED,
        image_quality="clear",
        summary_en="test",
        summary_fa="تست",
        findings=findings,
        overall_confidence=0.8,
        needs_manual_review=False,
        error=None,
    )


def rule(context: PolicyContext, rule_id: str):
    for evaluated_rule in context.rules_applied:
        if evaluated_rule.rule_id == rule_id:
            return evaluated_rule
    raise AssertionError(f"Rule not found: {rule_id}")
