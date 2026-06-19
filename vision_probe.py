from __future__ import annotations

import base64
import json
import logging
import mimetypes
import os
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
from dotenv import load_dotenv
from groq import Groq


ROOT = Path(__file__).resolve().parent
DATASET_DIR = ROOT / "dataset"
SAMPLE_CLAIMS_PATH = DATASET_DIR / "sample_claims.csv"
EVALUATION_DIR = ROOT / "evaluation"
RESULTS_PATH = EVALUATION_DIR / "vision_probe_results.json"
SUMMARY_PATH = EVALUATION_DIR / "vision_probe_summary.csv"

MODEL_ID = "meta-llama/llama-4-scout-17b-16e-instruct"
MAX_RETRIES = 3
RETRY_SECONDS = 2.0

ALLOWED_ISSUE_TYPES = {
    "dent",
    "scratch",
    "crack",
    "glass_shatter",
    "broken_part",
    "missing_part",
    "torn_packaging",
    "crushed_packaging",
    "water_damage",
    "stain",
    "none",
    "unknown",
}

ALLOWED_OBJECT_PARTS = {
    "front_bumper",
    "rear_bumper",
    "door",
    "hood",
    "windshield",
    "side_mirror",
    "headlight",
    "taillight",
    "fender",
    "quarter_panel",
    "body",
    "screen",
    "keyboard",
    "trackpad",
    "hinge",
    "lid",
    "corner",
    "port",
    "base",
    "box",
    "package_corner",
    "package_side",
    "seal",
    "label",
    "contents",
    "item",
    "unknown",
}


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def encode_image(image_path: Path) -> str:
    mime_type = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def image_id_from_path(image_path: str) -> str:
    return Path(image_path).stem


def resolve_image_paths(image_paths: str) -> list[Path]:
    paths = []
    for raw_path in str(image_paths).split(";"):
        raw_path = raw_path.strip()
        if raw_path:
            paths.append(DATASET_DIR / raw_path)
    return paths


def build_prompt(row: pd.Series, image_ids: list[str]) -> str:
    return f"""
You are the vision observation stage in a damage-evidence pipeline.

Your task is ONLY to describe what is visually observable in the provided images.
You are NOT a claim reviewer.

Do NOT decide whether the claim is supported.
Do NOT decide whether the claim is contradicted.
Do NOT decide whether there is not enough information.
Do NOT produce risk flags.
Do NOT produce final claim decisions.

Use the claim context only to focus visual inspection on relevant object areas.
If something is not visible, say it is not visible or unclear. Do not infer it.

Claim object context: {row["claim_object"]}
Claim conversation context: {row["user_claim"]}
Image IDs in order: {", ".join(image_ids)}

Return valid JSON only with this exact top-level shape:
{{
  "image_observations": [
    {{
      "image_id": "one of the provided image IDs",
      "visible_object": "car | laptop | package | other | unknown",
      "visible_parts": ["allowed visible object parts or unknown"],
      "visible_issue_types": ["dent | scratch | crack | glass_shatter | broken_part | missing_part | torn_packaging | crushed_packaging | water_damage | stain | none | unknown"],
      "damage_present": true,
      "quality_flags": ["blurry_image | cropped_or_obstructed | low_light_or_glare | wrong_angle | text_instruction_present | possible_manipulation | non_original_image | none"],
      "visibility_assessment": "short visual-only assessment",
      "confidence": 0.0,
      "uncertainties": ["short uncertainty notes"]
    }}
  ]
}}

Rules:
- Produce one image_observations entry per provided image.
- confidence must be a number from 0.0 to 1.0.
- damage_present must be true, false, or null when unclear.
- Use "none" in visible_issue_types only when the relevant visible area appears undamaged.
- Use "unknown" when the issue type or part cannot be determined visually.
""".strip()


def build_message_content(row: pd.Series, image_paths: list[Path], image_ids: list[str]) -> list[dict[str, Any]]:
    content: list[dict[str, Any]] = [{"type": "text", "text": build_prompt(row, image_ids)}]
    for image_path in image_paths:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": encode_image(image_path)},
            }
        )
    return content


def extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


def normalize_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    return [str(value).strip()]


def normalize_observation(observation: dict[str, Any], fallback_image_id: str) -> dict[str, Any]:
    image_id = str(observation.get("image_id") or fallback_image_id)
    confidence = observation.get("confidence", 0.0)
    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    damage_present = observation.get("damage_present")
    if damage_present not in (True, False, None):
        damage_present = None

    return {
        "image_id": image_id,
        "visible_object": str(observation.get("visible_object") or "unknown").strip().lower(),
        "visible_parts": normalize_list(observation.get("visible_parts")),
        "visible_issue_types": normalize_list(observation.get("visible_issue_types")),
        "damage_present": damage_present,
        "quality_flags": normalize_list(observation.get("quality_flags")),
        "visibility_assessment": str(observation.get("visibility_assessment") or "").strip(),
        "confidence": confidence,
        "uncertainties": normalize_list(observation.get("uncertainties")),
    }


def validate_response(payload: dict[str, Any], image_ids: list[str]) -> dict[str, Any]:
    observations = payload.get("image_observations")
    if not isinstance(observations, list):
        raise ValueError("Response missing image_observations list")

    normalized = []
    for index, image_id in enumerate(image_ids):
        raw = observations[index] if index < len(observations) and isinstance(observations[index], dict) else {}
        normalized.append(normalize_observation(raw, image_id))

    return {"image_observations": normalized}


def call_groq(client: Groq, row: pd.Series, image_paths: list[Path], image_ids: list[str]) -> tuple[str, dict[str, Any]]:
    missing = [str(path) for path in image_paths if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing image files: {missing}")

    content = build_message_content(row, image_paths, image_ids)
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            completion = client.chat.completions.create(
                model=MODEL_ID,
                messages=[{"role": "user", "content": content}],
                temperature=0,
                max_completion_tokens=2048,
                response_format={"type": "json_object"},
            )
            raw_text = completion.choices[0].message.content or ""
            parsed = extract_json_object(raw_text)
            validated = validate_response(parsed, image_ids)
            return raw_text, validated
        except Exception as exc:  # noqa: BLE001 - probe should retry SDK/API/JSON failures uniformly.
            last_error = exc
            logging.warning("Groq call failed on attempt %s/%s: %s", attempt, MAX_RETRIES, exc)
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_SECONDS * attempt)

    raise RuntimeError(f"Groq call failed after {MAX_RETRIES} attempts: {last_error}")


def flatten_predictions(observations: list[dict[str, Any]]) -> dict[str, Any]:
    visible_objects = {obs["visible_object"] for obs in observations}
    issue_types: set[str] = set()
    visible_parts: set[str] = set()
    damage_values: list[Any] = []
    confidences: list[float] = []

    for observation in observations:
        issue_types.update(item.lower() for item in observation["visible_issue_types"])
        visible_parts.update(item.lower() for item in observation["visible_parts"])
        damage_values.append(observation["damage_present"])
        confidences.append(observation["confidence"])

    if True in damage_values:
        damage_present: bool | None = True
    elif None in damage_values:
        damage_present = None
    else:
        damage_present = False

    return {
        "visible_objects": visible_objects,
        "predicted_issue_types": sorted(issue_types),
        "predicted_visible_parts": sorted(visible_parts),
        "damage_present": damage_present,
        "confidence": round(sum(confidences) / len(confidences), 3) if confidences else 0.0,
    }


def exact_or_none_match(expected: str, predicted_values: set[str]) -> bool:
    expected = str(expected).strip().lower()
    normalized = {value.strip().lower() for value in predicted_values}
    if expected == "none":
        return "none" in normalized or not normalized
    return expected in normalized


def compute_metric_summary(summary_df: pd.DataFrame) -> dict[str, Any]:
    successful = summary_df[summary_df["failed"] == False]  # noqa: E712 - pandas boolean comparison.
    if successful.empty:
        return {
            "object_match_rate": 0.0,
            "object_part_match_rate": 0.0,
            "issue_type_match_rate": 0.0,
            "evaluated_rows": 0,
        }

    return {
        "object_match_rate": round(float(successful["object_match"].mean()), 3),
        "object_part_match_rate": round(float(successful["object_part_match"].mean()), 3),
        "issue_type_match_rate": round(float(successful["issue_type_match"].mean()), 3),
        "evaluated_rows": int(len(successful)),
    }


def run_probe() -> None:
    configure_logging()
    load_dotenv()

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is required")

    EVALUATION_DIR.mkdir(parents=True, exist_ok=True)
    client = Groq(api_key=api_key)
    sample_df = pd.read_csv(SAMPLE_CLAIMS_PATH)

    results: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    failed_rows = 0

    for row_index, row in sample_df.iterrows():
        row_id = int(row_index) + 1
        image_paths = resolve_image_paths(row["image_paths"])
        image_ids = [image_id_from_path(path.name) for path in image_paths]
        logging.info("Processing row %s/%s with images: %s", row_id, len(sample_df), ", ".join(image_ids))

        result_record: dict[str, Any] = {
            "row_id": row_id,
            "claim_object": row["claim_object"],
            "user_claim": row["user_claim"],
            "image_paths": row["image_paths"],
            "expected_issue_type": row["issue_type"],
            "expected_object_part": row["object_part"],
            "raw_response": None,
            "parsed_response": None,
            "error": None,
        }

        try:
            raw_response, parsed_response = call_groq(client, row, image_paths, image_ids)
            observations = parsed_response["image_observations"]
            flattened = flatten_predictions(observations)
            visible_objects = flattened["visible_objects"]
            object_match = str(row["claim_object"]).lower() in visible_objects
            object_part_match = exact_or_none_match(row["object_part"], set(flattened["predicted_visible_parts"]))
            issue_type_match = exact_or_none_match(row["issue_type"], set(flattened["predicted_issue_types"]))

            result_record["raw_response"] = raw_response
            result_record["parsed_response"] = parsed_response

            summary_rows.append(
                {
                    "row_id": row_id,
                    "claim_object": row["claim_object"],
                    "expected_issue_type": row["issue_type"],
                    "expected_object_part": row["object_part"],
                    "predicted_issue_types": ";".join(flattened["predicted_issue_types"]) or "none",
                    "predicted_visible_parts": ";".join(flattened["predicted_visible_parts"]) or "unknown",
                    "damage_present": flattened["damage_present"],
                    "confidence": flattened["confidence"],
                    "object_match": object_match,
                    "object_part_match": object_part_match,
                    "issue_type_match": issue_type_match,
                    "failed": False,
                    "error": "",
                }
            )
        except Exception as exc:  # noqa: BLE001 - probe should keep processing rows after failures.
            failed_rows += 1
            logging.exception("Failed row %s", row_id)
            result_record["error"] = str(exc)
            summary_rows.append(
                {
                    "row_id": row_id,
                    "claim_object": row["claim_object"],
                    "expected_issue_type": row["issue_type"],
                    "expected_object_part": row["object_part"],
                    "predicted_issue_types": "",
                    "predicted_visible_parts": "",
                    "damage_present": None,
                    "confidence": 0.0,
                    "object_match": False,
                    "object_part_match": False,
                    "issue_type_match": False,
                    "failed": True,
                    "error": str(exc),
                }
            )

        results.append(result_record)

    summary_df = pd.DataFrame(summary_rows)
    metrics = compute_metric_summary(summary_df)
    RESULTS_PATH.write_text(
        json.dumps({"model": MODEL_ID, "metrics": metrics, "results": results}, indent=2),
        encoding="utf-8",
    )

    requested_columns = [
        "row_id",
        "claim_object",
        "expected_issue_type",
        "expected_object_part",
        "predicted_issue_types",
        "predicted_visible_parts",
        "damage_present",
        "confidence",
    ]
    summary_df.to_csv(SUMMARY_PATH, columns=requested_columns, index=False)

    print("Vision probe complete")
    print(f"total rows processed: {len(sample_df)}")
    print(f"failed rows: {failed_rows}")
    print("metric summary:")
    for metric_name, metric_value in metrics.items():
        print(f"  {metric_name}: {metric_value}")
    print(f"results json: {RESULTS_PATH}")
    print(f"summary csv: {SUMMARY_PATH}")
    print(f"requested summary columns: {', '.join(requested_columns)}")


if __name__ == "__main__":
    run_probe()
