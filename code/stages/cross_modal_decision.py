import json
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
