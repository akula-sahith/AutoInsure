from code.schemas import ClaimTarget, ImageObservationSet, EvidenceAssessment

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
