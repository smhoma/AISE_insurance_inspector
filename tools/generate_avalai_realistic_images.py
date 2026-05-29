from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
from urllib.request import urlopen

from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image


DEFAULT_BASE_URL = "https://api.avalai.ir/v1"
DEFAULT_MODEL = "gpt-image-1-mini"
DEFAULT_SIZE = "1024x1024"
DEFAULT_QUALITY = "low"


def main() -> None:
    args = parse_args()
    load_dotenv()

    api_key = os.getenv("AVALAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("Set AVALAI_API_KEY or OPENAI_API_KEY before generating images.")

    base_url = os.getenv("AVALAI_BASE_URL") or os.getenv("OPENAI_BASE_URL") or DEFAULT_BASE_URL
    timeout_seconds = float(os.getenv("AVALAI_IMAGE_TIMEOUT_SECONDS", "120"))
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout_seconds)

    scenarios_path = Path(args.scenarios)
    scenarios = json.loads(scenarios_path.read_text(encoding="utf-8"))

    generated = 0
    for scenario in scenarios:
        for image_record in scenario["images"]:
            output_path = Path(image_record["path"])
            if args.skip_existing_size and is_expected_size(output_path, args.size):
                prompt = build_prompt(scenario, image_record)
                image_record["generation"] = {
                    "provider": "avalai",
                    "base_url": base_url,
                    "model": args.model,
                    "size": args.size,
                    "quality": args.quality,
                    "prompt": prompt,
                    "status": "preexisting_generated_image",
                }
                print(f"[SKIP] {scenario['case_id']} {image_record['angle']} already has {args.size} image", flush=True)
                write_generation_summary(scenarios_path, scenarios)
                continue

            if args.skip_generated and image_record.get("generation") and Path(image_record["path"]).exists():
                print(f"[SKIP] {scenario['case_id']} {image_record['angle']} already generated", flush=True)
                continue

            if args.limit is not None and generated >= args.limit:
                write_generation_summary(scenarios_path, scenarios)
                print(f"Stopped after --limit={args.limit}")
                return

            prompt = build_prompt(scenario, image_record)
            print(f"[GEN] {scenario['case_id']} {image_record['angle']} -> {output_path}", flush=True)

            if args.dry_run:
                print(prompt)
                generated += 1
                continue

            image_bytes = generate_image_bytes(
                client=client,
                model=args.model,
                prompt=prompt,
                size=args.size,
                quality=args.quality,
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(image_bytes)
            normalize_image(output_path)

            image_record["generation"] = {
                "provider": "avalai",
                "base_url": base_url,
                "model": args.model,
                "size": args.size,
                "quality": args.quality,
                "prompt": prompt,
                "status": "generated",
            }
            write_generation_summary(scenarios_path, scenarios)
            generated += 1

    write_generation_summary(scenarios_path, scenarios)
    print(f"Generated {generated} realistic images with {args.model}.")


def build_prompt(scenario: dict, image_record: dict) -> str:
    angle = image_record["angle"]
    tags = image_record.get("damage_tags", [])
    damage_description = describe_damage(tags)

    return (
        "Photorealistic insurance claim evidence photo of a generic modern sedan. "
        "No people, no readable license plate, no logos, no text overlay, no watermark. "
        "Natural daylight, realistic street or parking-lot background, phone camera perspective, "
        "documentary style, sharp focus, realistic materials and reflections. "
        f"Camera angle: {angle} view of the vehicle. "
        f"Claim scenario: {scenario['title']}. "
        f"Visible damage requirements: {damage_description}. "
        "The image should look like a real uploaded claim photo, not an illustration, not CGI, not a diagram."
    )


def describe_damage(tags: list[str]) -> str:
    if not tags:
        return "vehicle appears intact from this angle with no obvious visible body damage"

    descriptions = {
        "front_bumper_dent": "dent and scuffing on the front bumper",
        "right_headlight_crack": "cracked right headlight lens",
        "front_corner_scuff": "scuff marks on the front corner",
        "left_door_dent": "large dent on the left door",
        "left_side_scratch": "horizontal scratches along the left side panels",
        "roof_rust": "old rust and corrosion on the roof panel",
        "roof_old_hole": "old corroded hole or flaking metal on the roof",
        "old_paint_peel": "old peeling paint and corrosion marks",
        "windshield_crack": "spiderweb crack in the windshield glass",
        "rear_bumper_dent": "dent and deformation on the rear bumper",
        "long_key_scratch": "long key scratch along the side doors",
        "missing_mirror": "missing side mirror with exposed mounting point",
        "right_door_scratch": "light scratches on the right door",
        "right_side_scuff": "minor scuffing on the right side",
        "hail_dents_roof": "many small hail dents on the roof",
        "hood_hail_dents": "many small hail dents on the hood",
        "waterline_mark": "subtle muddy waterline mark along the lower doors",
        "small_front_scratch": "only a small superficial scratch on the front bumper",
        "trunk_edge_rust": "old rust around the trunk edge",
    }
    return "; ".join(descriptions.get(tag, tag.replace("_", " ")) for tag in tags)


def generate_image_bytes(client: OpenAI, model: str, prompt: str, size: str, quality: str) -> bytes:
    response = client.images.generate(
        model=model,
        prompt=prompt,
        size=size,
        quality=quality,
        n=1,
        response_format="b64_json",
    )
    item = response.data[0]
    b64_json = getattr(item, "b64_json", None)
    if b64_json:
        return base64.b64decode(b64_json)

    url = getattr(item, "url", None)
    if url:
        with urlopen(url, timeout=60) as response_obj:
            return response_obj.read()

    raise RuntimeError("Image response did not contain b64_json or url.")


def normalize_image(path: Path) -> None:
    with Image.open(path) as image:
        image.convert("RGB").save(path, format="PNG")


def is_expected_size(path: Path, size: str) -> bool:
    if not path.exists() or "x" not in size:
        return False
    expected = tuple(int(part) for part in size.lower().split("x", 1))
    try:
        with Image.open(path) as image:
            return image.size == expected
    except Exception:
        return False


def write_generation_summary(scenarios_path: Path, scenarios: list[dict]) -> None:
    scenarios_path.write_text(json.dumps(scenarios, ensure_ascii=False, indent=2), encoding="utf-8")
    scenarios_md = scenarios_path.with_suffix(".md")
    if scenarios_md.exists():
        scenarios_md.write_text(build_markdown(scenarios), encoding="utf-8")
    for scenario in scenarios:
        case_path = scenarios_path.parent / scenario["case_id"] / "scenario.json"
        case_path.write_text(json.dumps(scenario, ensure_ascii=False, indent=2), encoding="utf-8")


def build_markdown(records: list[dict]) -> str:
    lines = ["# Synthetic Claim Scenarios", ""]
    lines.append("Each case contains five AI-generated realistic angle images: front, rear, left, right, and top.")
    lines.append("")
    for record in records:
        lines.append(f"## {record['case_id']}: {record['title']}")
        lines.append(f"- Expected action: `{record['expected_action']}`")
        lines.append(f"- Fraud risk hint: `{record['fraud_risk_hint']}`")
        lines.append(f"- Transcript EN: {record['transcript_en']}")
        lines.append(f"- Transcript FA: {record['transcript_fa']}")
        lines.append("- Images:")
        for image in record["images"]:
            generation = image.get("generation", {})
            model = generation.get("model", "not_generated")
            lines.append(f"  - `{image['angle']}`: `{image['path']}` tags={image['damage_tags']} model=`{model}`")
        lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Replace synthetic drawings with AvalAI-generated realistic images.")
    parser.add_argument("--scenarios", default="synthetic_data/scenarios.json")
    parser.add_argument("--model", default=os.getenv("AVALAI_IMAGE_MODEL", DEFAULT_MODEL))
    parser.add_argument("--size", default=os.getenv("AVALAI_IMAGE_SIZE", DEFAULT_SIZE))
    parser.add_argument("--quality", default=os.getenv("AVALAI_IMAGE_QUALITY", DEFAULT_QUALITY))
    parser.add_argument("--limit", type=int, default=None, help="Generate only the first N images.")
    parser.add_argument("--skip-generated", action="store_true", help="Skip images that already have generation metadata.")
    parser.add_argument("--skip-existing-size", action="store_true", help="Skip existing images that already match --size.")
    parser.add_argument("--dry-run", action="store_true", help="Print prompts without calling the API.")
    return parser.parse_args()


if __name__ == "__main__":
    main()
