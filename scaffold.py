import os
from pathlib import Path

BASE_DIR = Path(r"c:\Users\akula\Desktop\PROJECTS\hackerrank-orchestrate-june26")
PROMPT_DIR = BASE_DIR / "code" / "prompts"
STAGES_DIR = BASE_DIR / "code" / "stages"

PROMPT_DIR.mkdir(parents=True, exist_ok=True)
STAGES_DIR.mkdir(parents=True, exist_ok=True)

prompts = {
    "claim_understanding.txt": """You are an expert claims processor. Your task is to understand the user's claim from a conversation transcript.
Extract the relevant object, claimed issue, claimed part, and provide a short summary.

Claim Object Context: {claim_object}
User Conversation:
{user_claim}

Rules for JSON Extraction:
1. 'claimed_issue' MUST be one of: dent, scratch, crack, glass_shatter, broken_part, missing_part, torn_packaging, crushed_packaging, water_damage, stain, none, unknown.
2. 'claimed_part' MUST be one of the allowed parts for the given object. If not found, use "unknown".
    - Car: front_bumper, rear_bumper, door, hood, windshield, side_mirror, headlight, taillight, fender, quarter_panel, body
    - Laptop: screen, keyboard, trackpad, hinge, lid, corner, port, base, body
    - Package: box, package_corner, package_side, seal, label, contents, item
3. If the user mentions multiple parts or is vague, set 'ambiguity_flag' to true. Otherwise, false.
""",
    "vision_analysis.txt": """You are an expert visual damage inspector. Your task is to ONLY observe what is visible in the provided images. Do NOT judge if the claim is valid or make final decisions.

Target Claim Object: {claim_object}
Target Claimed Part: {claimed_part}

Rules for JSON Extraction:
1. 'visible_object' should be the name of the object you see.
2. 'visible_parts' MUST only contain enums from the allowed list:
    - Car: front_bumper, rear_bumper, door, hood, windshield, side_mirror, headlight, taillight, fender, quarter_panel, body
    - Laptop: screen, keyboard, trackpad, hinge, lid, corner, port, base, body
    - Package: box, package_corner, package_side, seal, label, contents, item
3. 'visible_issue_types' MUST only contain enums: dent, scratch, crack, glass_shatter, broken_part, missing_part, torn_packaging, crushed_packaging, water_damage, stain, none, unknown.
4. 'quality_flags' MUST only contain enums: none, blurry_image, cropped_or_obstructed, low_light_or_glare, wrong_angle, wrong_object, wrong_object_part, damage_not_visible, possible_manipulation, non_original_image, text_instruction_present.
5. Provide a short 'visibility_assessment' explaining what you see clearly.
""",
    "cross_modal_decision.txt": """You are the final claim adjudicator.
You must synthesize the user claim, the visual evidence, the evidence assessment, and the user risk assessment to make a final decision.

Inputs:
ClaimTarget: {claim_target}
ImageObservationSet: {image_observation_set}
EvidenceAssessment: {evidence_assessment}
RiskAssessment: {risk_assessment}

Rules for JSON Extraction:
1. 'claim_status' MUST be: supported, contradicted, or not_enough_information.
2. 'claim_status_justification' must be a concise, image-grounded explanation.
3. 'issue_type' and 'object_part' must be the final determined enums based primarily on visual truth.
4. 'severity' MUST be: none, low, medium, high, unknown.
5. 'supporting_image_ids' must list only the image IDs that support the decision. If none are sufficient, return an empty list.
"""
}

for name, content in prompts.items():
    (PROMPT_DIR / name).write_text(content, encoding="utf-8")

stages = {
    "__init__.py": "",
    "claim_understanding.py": """import json
from code.config import Config
from code.schemas import ClaimTarget
from code.groq_client import call_groq_structured

async def run(claim_object: str, user_claim: str) -> ClaimTarget:
    prompt = (Config.PROMPT_DIR / "claim_understanding.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{claim_object}", claim_object).replace("{user_claim}", user_claim)
    
    return await call_groq_structured(
        model=Config.CLAIM_MODEL,
        system_prompt=prompt,
        user_content=[{"type": "text", "text": "Extract the claim details."}],
        response_schema=ClaimTarget
    )
""",
    "vision_analysis.py": """import json
from code.config import Config
from code.schemas import ImageObservation, ImageObservationSet, ClaimTarget
from code.groq_client import call_groq_structured

async def run(claim_object: str, claimed_part: str, image_records: list) -> ImageObservationSet:
    prompt = (Config.PROMPT_DIR / "vision_analysis.txt").read_text(encoding="utf-8")
    prompt = prompt.replace("{claim_object}", claim_object).replace("{claimed_part}", claimed_part)
    
    observations = []
    # For now, process images one by one or all together. The architecture suggests per-image observation.
    for record in image_records:
        user_content = [
            {"type": "text", "text": f"Analyze this image (ID: {record['image_id']})."}
        ]
        if record['base64']:
            user_content.append({"type": "image_url", "image_url": {"url": record['base64']}})
            
        obs = await call_groq_structured(
            model=Config.VISION_MODEL,
            system_prompt=prompt,
            user_content=user_content,
            response_schema=ImageObservation
        )
        # Enforce image_id assignment
        obs.image_id = record['image_id']
        observations.append(obs)
        
    return ImageObservationSet(observations=observations)
""",
    "evidence_assessment.py": """from code.schemas import ClaimTarget, ImageObservationSet, EvidenceAssessment

def run(claim_target: ClaimTarget, obs_set: ImageObservationSet, evidence_reqs: list) -> EvidenceAssessment:
    # Deterministic logic
    valid_image = False
    evidence_standard_met = False
    reasons = []
    
    for obs in obs_set.observations:
        if "none" in obs.quality_flags or not obs.quality_flags:
            valid_image = True
        
        # Check if the claimed part is visible
        if claim_target.claimed_part in obs.visible_parts or claim_target.claimed_part == "unknown":
            evidence_standard_met = True
            reasons.append(f"Part {claim_target.claimed_part} is visible in {obs.image_id}.")
            
    if not valid_image:
        reasons.append("No images are of sufficient quality.")
    if not evidence_standard_met:
        reasons.append(f"The required part ({claim_target.claimed_part}) is not clearly visible.")
        
    return EvidenceAssessment(
        evidence_standard_met=evidence_standard_met,
        evidence_standard_met_reason=" ".join(reasons) if reasons else "Evidence standard met.",
        valid_image=valid_image
    )
""",
    "risk_assessment.py": """from code.schemas import RiskAssessment, ImageObservationSet

def run(user_history: dict, obs_set: ImageObservationSet) -> RiskAssessment:
    flags = set()
    
    # Collect visual risk flags
    for obs in obs_set.observations:
        for flag in obs.quality_flags:
            if flag and flag != "none":
                flags.add(flag)
                
    # Check user history
    if user_history.get("history_flags") and user_history["history_flags"] != "none":
        flags.add("user_history_risk")
        
    history_summary = user_history.get("history_summary", "No history available.")
    
    if not flags:
        flags.add("none")
        
    return RiskAssessment(
        risk_flags=list(flags),
        history_summary=history_summary
    )
""",
    "cross_modal_decision.py": """import json
from code.config import Config
from code.schemas import ClaimTarget, ImageObservationSet, EvidenceAssessment, RiskAssessment, FinalDecision
from code.groq_client import call_groq_structured

async def run(claim_target: ClaimTarget, obs_set: ImageObservationSet, ev_assess: EvidenceAssessment, risk_assess: RiskAssessment) -> FinalDecision:
    prompt = (Config.PROMPT_DIR / "cross_modal_decision.txt").read_text(encoding="utf-8")
    
    prompt = prompt.replace("{claim_target}", claim_target.model_dump_json())
    prompt = prompt.replace("{image_observation_set}", obs_set.model_dump_json())
    prompt = prompt.replace("{evidence_assessment}", ev_assess.model_dump_json())
    prompt = prompt.replace("{risk_assessment}", risk_assess.model_dump_json())
    
    return await call_groq_structured(
        model=Config.DECISION_MODEL,
        system_prompt=prompt,
        user_content=[{"type": "text", "text": "Make the final decision based on the provided artifacts."}],
        response_schema=FinalDecision
    )
""",
    "output_generation.py": """from code.schemas import OutputRow, FinalDecision, EvidenceAssessment, RiskAssessment

def run(row: dict, ev_assess: EvidenceAssessment, risk_assess: RiskAssessment, decision: FinalDecision) -> OutputRow:
    
    supp_ids = ";".join(decision.supporting_image_ids) if decision.supporting_image_ids else "none"
    flags = ";".join(risk_assess.risk_flags) if risk_assess.risk_flags else "none"
    
    return OutputRow(
        user_id=row['user_id'],
        image_paths=row['image_paths'],
        user_claim=row['user_claim'],
        claim_object=row['claim_object'],
        evidence_standard_met=ev_assess.evidence_standard_met,
        evidence_standard_met_reason=ev_assess.evidence_standard_met_reason,
        risk_flags=flags,
        issue_type=decision.issue_type,
        object_part=decision.object_part,
        claim_status=decision.claim_status,
        claim_status_justification=decision.claim_status_justification,
        supporting_image_ids=supp_ids,
        valid_image=ev_assess.valid_image,
        severity=decision.severity
    )
"""
}

for name, content in stages.items():
    (STAGES_DIR / name).write_text(content, encoding="utf-8")

print("Generated prompts and stages successfully.")
