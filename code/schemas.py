from pydantic import BaseModel, Field
from typing import List, Optional, Literal

# --- ENUMS based on problem_statement.md ---

ClaimObject = Literal["car", "laptop", "package"]

IssueType = Literal[
    "dent", "scratch", "crack", "glass_shatter", "broken_part",
    "missing_part", "torn_packaging", "crushed_packaging",
    "water_damage", "stain", "none", "unknown"
]

CarPart = Literal[
    "front_bumper", "rear_bumper", "door", "hood", "windshield",
    "side_mirror", "headlight", "taillight", "fender", "quarter_panel",
    "body", "unknown"
]

LaptopPart = Literal[
    "screen", "keyboard", "trackpad", "hinge", "lid", "corner",
    "port", "base", "body", "unknown"
]

PackagePart = Literal[
    "box", "package_corner", "package_side", "seal", "label",
    "contents", "item", "unknown"
]

ObjectPart = Literal[CarPart, LaptopPart, PackagePart]

ClaimStatus = Literal["supported", "contradicted", "not_enough_information"]

RiskFlag = Literal[
    "none", "blurry_image", "cropped_or_obstructed", "low_light_or_glare",
    "wrong_angle", "wrong_object", "wrong_object_part", "damage_not_visible",
    "claim_mismatch", "possible_manipulation", "non_original_image",
    "text_instruction_present", "user_history_risk", "manual_review_required"
]

Severity = Literal["none", "low", "medium", "high", "unknown"]

# --- INTERMEDIATE ARTIFACTS ---

class ClaimTarget(BaseModel):
    """Output from the Claim Understanding Stage."""
    claim_object: ClaimObject
    claimed_issue: IssueType = Field(description="The issue extracted from the user claim.")
    claimed_part: ObjectPart = Field(description="The object part extracted from the user claim.")
    summary: str = Field(description="Short summary of what the user is claiming.")
    ambiguity_flag: bool = Field(description="True if the claim is vague or specifies multiple parts/issues.")

class ImageObservation(BaseModel):
    """Output from Vision Analysis for a single image."""
    image_id: str
    visible_object: str
    visible_parts: List[str]
    visible_issue_types: List[str]
    damage_present: Optional[bool]
    quality_flags: List[RiskFlag]
    visibility_assessment: str = Field(description="Explanation of what is visible.")
    confidence: float

class ImageObservationSet(BaseModel):
    """Output from the Vision Analysis Stage (all images)."""
    observations: List[ImageObservation]

class EvidenceAssessment(BaseModel):
    """Output from the Evidence Assessment Stage."""
    evidence_standard_met: bool
    evidence_standard_met_reason: str
    valid_image: bool

class RiskAssessment(BaseModel):
    """Output from the Risk Assessment Stage."""
    risk_flags: List[RiskFlag]
    history_summary: str

class FinalDecision(BaseModel):
    """Output from the Cross-Modal Decision Stage."""
    claim_status: ClaimStatus
    claim_status_justification: str
    issue_type: IssueType
    object_part: ObjectPart
    severity: Severity
    supporting_image_ids: List[str]

class OutputRow(BaseModel):
    """Final Output Schema for CSV."""
    user_id: str
    image_paths: str
    user_claim: str
    claim_object: ClaimObject
    evidence_standard_met: bool
    evidence_standard_met_reason: str
    risk_flags: str  # Semicolon separated
    issue_type: IssueType
    object_part: ObjectPart
    claim_status: ClaimStatus
    claim_status_justification: str
    supporting_image_ids: str  # Semicolon separated, or "none"
    valid_image: bool
    severity: Severity
