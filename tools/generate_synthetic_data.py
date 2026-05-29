from __future__ import annotations

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUTPUT_DIR = Path("synthetic_data")
ANGLES = ["front", "rear", "left", "right", "top"]
IMAGE_SIZE = (960, 640)


SCENARIOS = [
    {
        "case_id": "synthetic_case_01",
        "title": "Honest front pole impact",
        "expected_action": "approve",
        "fraud_risk_hint": 8,
        "transcript_en": "I was leaving a parking lot and hit a concrete pole from the front. The front bumper and right headlight are damaged.",
        "transcript_fa": "داشتم از پارکینگ خارج می شدم و از جلو به ستون بتنی خوردم. سپر جلو و چراغ سمت راست آسیب دیده است.",
        "damage_by_angle": {
            "front": ["front_bumper_dent", "right_headlight_crack"],
            "left": [],
            "right": ["front_corner_scuff"],
            "rear": [],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_02",
        "title": "Rear impact story with visible side damage",
        "expected_action": "investigate",
        "fraud_risk_hint": 78,
        "transcript_en": "A truck hit me from behind on the highway and crushed the trunk and rear bumper.",
        "transcript_fa": "در اتوبان یک کامیون از عقب به من زد و صندوق عقب و سپر عقب کاملا خراب شد.",
        "damage_by_angle": {
            "front": [],
            "left": ["left_door_dent", "left_side_scratch"],
            "right": [],
            "rear": [],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_03",
        "title": "Claimed new roof branch damage with old rust",
        "expected_action": "investigate",
        "fraud_risk_hint": 86,
        "transcript_en": "A heavy tree branch fell on the roof yesterday and crushed it.",
        "transcript_fa": "دیروز یک شاخه سنگین درخت روی سقف ماشین افتاد و سقف را مچاله کرد.",
        "damage_by_angle": {
            "top": ["roof_rust", "roof_old_hole"],
            "left": ["old_paint_peel"],
            "right": [],
            "front": [],
            "rear": [],
        },
    },
    {
        "case_id": "synthetic_case_04",
        "title": "Bundled windshield and rear bumper damage",
        "expected_action": "investigate",
        "fraud_risk_hint": 62,
        "transcript_en": "A rock broke my windshield, then I braked and another car hit my rear bumper. I want both covered together.",
        "transcript_fa": "سنگ به شیشه جلو خورد و شیشه شکست، بعد ترمز کردم و ماشین عقبی به سپر عقب زد. خسارت هر دو را می خواهم.",
        "damage_by_angle": {
            "front": ["windshield_crack"],
            "rear": ["rear_bumper_dent"],
            "left": [],
            "right": [],
            "top": ["windshield_crack"],
        },
    },
    {
        "case_id": "synthetic_case_05",
        "title": "Vandalism key scratch and stolen mirror",
        "expected_action": "inspect",
        "fraud_risk_hint": 35,
        "transcript_en": "Someone scratched the whole side of my car with a key and stole the side mirror.",
        "transcript_fa": "یک نفر با کلید کنار ماشین را خط انداخته و آینه بغل را هم دزدیده است.",
        "damage_by_angle": {
            "left": ["long_key_scratch", "missing_mirror"],
            "front": [],
            "rear": [],
            "right": [],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_06",
        "title": "Consistent minor parking scrape",
        "expected_action": "approve",
        "fraud_risk_hint": 12,
        "transcript_en": "I scraped the right side against a low parking wall. The right door has light scratches.",
        "transcript_fa": "کنار دیوار کوتاه پارکینگ کشیده شد و در سمت راست خط و خش سطحی دارد.",
        "damage_by_angle": {
            "right": ["right_door_scratch", "right_side_scuff"],
            "front": [],
            "rear": [],
            "left": [],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_07",
        "title": "Hail dents on roof and hood",
        "expected_action": "inspect",
        "fraud_risk_hint": 28,
        "transcript_en": "There was hail last night. The roof and hood now have many small dents.",
        "transcript_fa": "دیشب تگرگ آمد و الان سقف و کاپوت پر از فرورفتگی های کوچک است.",
        "damage_by_angle": {
            "top": ["hail_dents_roof"],
            "front": ["hood_hail_dents"],
            "left": [],
            "right": [],
            "rear": [],
        },
    },
    {
        "case_id": "synthetic_case_08",
        "title": "Flood claim with no visible body damage",
        "expected_action": "inspect",
        "fraud_risk_hint": 45,
        "transcript_en": "Water entered the car during street flooding. The engine will not start, but the body looks normal.",
        "transcript_fa": "در آب گرفتگی خیابان آب وارد ماشین شد. موتور روشن نمی شود اما بدنه ظاهرا سالم است.",
        "damage_by_angle": {
            "front": [],
            "rear": [],
            "left": ["waterline_mark"],
            "right": ["waterline_mark"],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_09",
        "title": "Exaggerated total-loss front crash",
        "expected_action": "investigate",
        "fraud_risk_hint": 72,
        "transcript_en": "The whole front of the car is destroyed after a major crash, and I think it is a total loss.",
        "transcript_fa": "جلوی ماشین بعد از تصادف شدید کاملا نابود شده و فکر می کنم خودرو از بین رفته است.",
        "damage_by_angle": {
            "front": ["small_front_scratch"],
            "left": [],
            "right": [],
            "rear": [],
            "top": [],
        },
    },
    {
        "case_id": "synthetic_case_10",
        "title": "Rear-end damage mixed with old corrosion",
        "expected_action": "inspect",
        "fraud_risk_hint": 51,
        "transcript_en": "Another car hit me from behind. The rear bumper is bent, but there is also old rust around the trunk edge.",
        "transcript_fa": "ماشین دیگری از عقب به من زد. سپر عقب خم شده ولی کنار صندوق هم زنگ زدگی قدیمی دارد.",
        "damage_by_angle": {
            "rear": ["rear_bumper_dent", "trunk_edge_rust"],
            "left": [],
            "right": [],
            "front": [],
            "top": [],
        },
    },
]


def main() -> None:
    random.seed(42)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    root_records = []
    for index, scenario in enumerate(SCENARIOS, start=1):
        case_dir = OUTPUT_DIR / scenario["case_id"]
        image_dir = case_dir / "images"
        image_dir.mkdir(parents=True, exist_ok=True)

        image_records = []
        for angle in ANGLES:
            image_path = image_dir / f"{scenario['case_id']}_{angle}.png"
            draw_case_angle(scenario, angle, image_path, index)
            image_records.append(
                {
                    "angle": angle,
                    "path": str(image_path),
                    "damage_tags": scenario["damage_by_angle"].get(angle, []),
                }
            )

        record = {
            "case_id": scenario["case_id"],
            "title": scenario["title"],
            "expected_action": scenario["expected_action"],
            "fraud_risk_hint": scenario["fraud_risk_hint"],
            "transcript_en": scenario["transcript_en"],
            "transcript_fa": scenario["transcript_fa"],
            "images": image_records,
        }
        (case_dir / "scenario.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        (case_dir / "transcript_en.txt").write_text(scenario["transcript_en"], encoding="utf-8")
        (case_dir / "transcript_fa.txt").write_text(scenario["transcript_fa"], encoding="utf-8")
        root_records.append(record)

    (OUTPUT_DIR / "scenarios.json").write_text(json.dumps(root_records, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTPUT_DIR / "scenarios.md").write_text(build_markdown(root_records), encoding="utf-8")
    print(f"Generated {len(root_records)} synthetic cases in {OUTPUT_DIR}")


def draw_case_angle(scenario: dict, angle: str, image_path: Path, case_index: int) -> None:
    image = Image.new("RGB", IMAGE_SIZE, "#eef2f6")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    color = ["#d8dee9", "#d7e3fc", "#f7d9c4", "#d5f5e3", "#f6e6ff"][case_index % 5]

    draw.rectangle((0, 0, IMAGE_SIZE[0], 74), fill="#1f2937")
    draw.text((24, 22), f"{scenario['case_id']} | {angle.upper()} | {scenario['title']}", fill="white", font=font)
    draw.text((24, 92), f"Expected action: {scenario['expected_action']} | Fraud hint: {scenario['fraud_risk_hint']}", fill="#111827", font=font)

    if angle in {"left", "right"}:
        draw_side_view(draw, color)
    elif angle == "front":
        draw_front_view(draw, color)
    elif angle == "rear":
        draw_rear_view(draw, color)
    else:
        draw_top_view(draw, color)

    tags = scenario["damage_by_angle"].get(angle, [])
    for tag_index, tag in enumerate(tags):
        draw_damage(draw, angle, tag, tag_index)

    if not tags:
        draw.text((730, 580), "No visible damage", fill="#166534", font=font)
    else:
        draw.text((24, 580), "Damage tags: " + ", ".join(tags), fill="#7f1d1d", font=font)

    image.save(image_path)


def draw_side_view(draw: ImageDraw.ImageDraw, color: str) -> None:
    draw.rounded_rectangle((170, 250, 790, 430), radius=36, fill=color, outline="#111827", width=4)
    draw.polygon([(285, 250), (380, 170), (585, 170), (700, 250)], fill="#bfdbfe", outline="#111827")
    draw.rectangle((395, 178, 485, 247), fill="#dbeafe", outline="#111827", width=2)
    draw.rectangle((500, 178, 620, 247), fill="#dbeafe", outline="#111827", width=2)
    draw.ellipse((240, 390, 340, 490), fill="#111827")
    draw.ellipse((620, 390, 720, 490), fill="#111827")
    draw.ellipse((268, 418, 312, 462), fill="#9ca3af")
    draw.ellipse((648, 418, 692, 462), fill="#9ca3af")
    draw.rectangle((470, 260, 485, 420), fill="#111827")
    draw.rectangle((610, 265, 625, 405), fill="#111827")
    draw.rectangle((150, 310, 180, 345), fill="#111827")


def draw_front_view(draw: ImageDraw.ImageDraw, color: str) -> None:
    draw.rounded_rectangle((255, 195, 705, 465), radius=38, fill=color, outline="#111827", width=4)
    draw.rectangle((315, 225, 645, 325), fill="#dbeafe", outline="#111827", width=3)
    draw.rectangle((285, 360, 675, 430), fill="#cbd5e1", outline="#111827", width=3)
    draw.ellipse((300, 355, 385, 415), fill="#fef3c7", outline="#111827")
    draw.ellipse((575, 355, 660, 415), fill="#fef3c7", outline="#111827")
    draw.rectangle((420, 378, 540, 416), fill="#111827")


def draw_rear_view(draw: ImageDraw.ImageDraw, color: str) -> None:
    draw.rounded_rectangle((255, 195, 705, 465), radius=38, fill=color, outline="#111827", width=4)
    draw.rectangle((330, 225, 630, 320), fill="#dbeafe", outline="#111827", width=3)
    draw.rectangle((285, 365, 675, 435), fill="#cbd5e1", outline="#111827", width=3)
    draw.rectangle((300, 360, 370, 415), fill="#ef4444", outline="#111827")
    draw.rectangle((590, 360, 660, 415), fill="#ef4444", outline="#111827")
    draw.rectangle((425, 382, 535, 418), fill="#f9fafb", outline="#111827")


def draw_top_view(draw: ImageDraw.ImageDraw, color: str) -> None:
    draw.rounded_rectangle((260, 150, 700, 510), radius=65, fill=color, outline="#111827", width=4)
    draw.rectangle((325, 205, 635, 300), fill="#dbeafe", outline="#111827", width=3)
    draw.rectangle((330, 365, 630, 450), fill="#dbeafe", outline="#111827", width=3)
    draw.line((480, 160, 480, 505), fill="#111827", width=2)
    draw.rectangle((300, 315, 660, 350), fill="#cbd5e1", outline="#111827")


def draw_damage(draw: ImageDraw.ImageDraw, angle: str, tag: str, index: int) -> None:
    anchors = {
        "front": [(610, 385), (350, 385), (480, 260)],
        "rear": [(500, 400), (610, 390), (355, 390)],
        "left": [(350, 335), (560, 335), (180, 320)],
        "right": [(600, 335), (430, 340), (180, 320)],
        "top": [(480, 250), (500, 385), (410, 225)],
    }
    x, y = anchors[angle][index % len(anchors[angle])]

    if "rust" in tag or "old" in tag or "peel" in tag:
        for offset in range(0, 70, 14):
            draw.ellipse((x + offset, y, x + offset + 28, y + 18), fill="#92400e", outline="#451a03")
            draw.arc((x + offset - 5, y - 8, x + offset + 36, y + 24), 20, 300, fill="#f97316", width=2)
    elif "crack" in tag or "glass" in tag or "headlight" in tag:
        points = [(x, y), (x + 18, y - 35), (x + 42, y + 15), (x + 72, y - 25), (x + 105, y + 20)]
        draw.line(points, fill="#111827", width=4)
        for px, py in points[1:-1]:
            draw.line((px, py, px + 35, py - 18), fill="#111827", width=2)
            draw.line((px, py, px - 22, py + 20), fill="#111827", width=2)
    elif "scratch" in tag or "scuff" in tag:
        for offset in range(0, 88, 18):
            draw.line((x, y + offset, x + 170, y + offset - 40), fill="#f8fafc", width=6)
            draw.line((x, y + offset + 3, x + 170, y + offset - 37), fill="#111827", width=1)
    elif "missing_mirror" in tag:
        draw.rectangle((x - 30, y - 30, x + 45, y + 45), fill="#111827")
        draw.line((x - 20, y - 20, x + 35, y + 35), fill="#ef4444", width=5)
        draw.line((x + 35, y - 20, x - 20, y + 35), fill="#ef4444", width=5)
    elif "waterline" in tag:
        draw.line((180, 350, 790, 350), fill="#0284c7", width=5)
        draw.text((700, 360), "waterline", fill="#075985", font=ImageFont.load_default())
    elif "hail" in tag:
        random.seed(tag)
        for _ in range(18):
            px = x + random.randint(-120, 120)
            py = y + random.randint(-70, 70)
            draw.ellipse((px, py, px + 18, py + 12), outline="#334155", width=3)
    else:
        draw.ellipse((x - 45, y - 32, x + 110, y + 58), fill="#94a3b8", outline="#111827", width=4)
        draw.arc((x - 30, y - 30, x + 90, y + 55), 10, 340, fill="#ef4444", width=5)


def build_markdown(records: list[dict]) -> str:
    lines = ["# Synthetic Claim Scenarios", ""]
    lines.append("Each case contains five generated angle images: front, rear, left, right, and top.")
    lines.append("")
    for record in records:
        lines.append(f"## {record['case_id']}: {record['title']}")
        lines.append(f"- Expected action: `{record['expected_action']}`")
        lines.append(f"- Fraud risk hint: `{record['fraud_risk_hint']}`")
        lines.append(f"- Transcript EN: {record['transcript_en']}")
        lines.append(f"- Transcript FA: {record['transcript_fa']}")
        lines.append("- Images:")
        for image in record["images"]:
            lines.append(f"  - `{image['angle']}`: `{image['path']}` tags={image['damage_tags']}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
