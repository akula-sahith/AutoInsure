import json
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
