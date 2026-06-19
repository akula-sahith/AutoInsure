from code.schemas import RiskAssessment, ImageObservationSet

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
