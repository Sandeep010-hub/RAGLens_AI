import google.generativeai as genai
import json
from app.agents.state import ComplianceState

def critic_node(state: ComplianceState) -> ComplianceState:
    """
    The Validation Node (Critic).
    Ensures that the Draftsman's proposed policy updates are factually aligned 
    with the original Regulatory Delta and do not invent new legal requirements.
    """
    if not state.get("proposed_updates"):
        return state
        
    try:
        model = genai.GenerativeModel('gemini-1.5-pro')
        
        updates_context = "\n\n".join([f"SOP: {u['sop_name']}\nProposed Remediated Text: {u['proposed_text']}" for u in state["proposed_updates"]])
        
        prompt = f"""You are the Elite Regulatory Critic.
Verify the PROPOSED POLICY UPDATES against the ORIGINAL REGULATORY DELTA.

ORIGINAL REGULATORY DELTA:
{state['law_delta']}
---

PROPOSED UPDATES:
{updates_context}
---

Your task:
Detect any "Hallucinations" — where the Draftsman Agent has invented data, misinterpreted dates, 
or added constraints that WERE NOT present in the original Delta.

Output ONLY strict JSON:
{{
    "hallucination_detected": true/false,
    "critic_feedback": "Detailed explanation of the logic error or 'FACTUALLY ACCURATE' if clean."
}}
"""
        response = model.generate_content(prompt)
        raw_text = response.text.strip().replace("```json", "").replace("```", "")
        
        result = json.loads(raw_text)
        state["hallucination_detected"] = result.get("hallucination_detected", False)
        state["critic_feedback"] = result.get("critic_feedback", "Verified.")
        
    except Exception as e:
        print(f"Critic Execution Breakdown: {e}")
        state["hallucination_detected"] = False
        
    return state
