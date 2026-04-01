import google.generativeai as genai
from app.agents.state import ComplianceState

def draftsman_node(state: ComplianceState) -> ComplianceState:
    """
    Drafting Service: The final node triggered upon detected Delta Drift.
    Drafts an elite 'Proposed Update' bridging the SOP gap.
    """
    if not state.get("drift_detected") or not state.get("drift_details"):
        return state
        
    model = genai.GenerativeModel('gemini-1.5-pro')
    updates = []
    
    for drift in state["drift_details"]:
        prompt = f"""You are a top-tier Corporate Legal Draftsman.
A regulatory compliance drift was identified in our standard operating procedure: "{drift.get('sop_name')}"

Auditor's Reasoning Trace:
{drift.get('reasoning')}

Original Outdated SOP Section:
{drift.get('non_compliant_section')}

New Regulatory Context (The Law):
{state['law_delta']}

Task Requirements:
Rewrite the Outdated Section so it strictly complies with the New Regulatory Context.
Use enterprise-grade, authoritative professional language.
Output ONLY the new proposed SOP text formatted in strict GitHub-flavored Markdown. No pleasantries. No JSON.
"""
        response = model.generate_content(prompt)
        updates.append({
            "sop_name": drift.get('sop_name'),
            "proposed_markdown": response.text.strip()
        })
        
    state["proposed_updates"] = updates
    return state
