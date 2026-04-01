from typing import TypedDict, List, Dict, Any, Optional

class ComplianceState(TypedDict):
    """LangGraph State Object tracking the lifecycle of a Regulatory Audit."""
    department: str
    law_id: Optional[str]
    law_delta: str
    law_title: str
    law_section: str
    relevant_sops: List[Dict[str, Any]]
    drift_detected: bool
    drift_details: List[Dict[str, Any]]
    proposed_updates: List[Dict[str, str]]
    hallucination_detected: Optional[bool]
    critic_feedback: Optional[str]
