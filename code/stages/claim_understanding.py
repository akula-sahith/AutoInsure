import json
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
