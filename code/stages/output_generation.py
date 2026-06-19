from code.schemas import OutputRow, FinalDecision, EvidenceAssessment, RiskAssessment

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
