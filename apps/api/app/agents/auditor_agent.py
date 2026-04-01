from app.core.supabase_client import supabase
from app.agents.state import ComplianceState
from app.services.vision_service import get_text_embedding
import google.generativeai as genai
import json

def auditor_node(state: ComplianceState) -> ComplianceState:
    """
    The Auditor Agent.
    Executes Semantic Search using offloaded Supabase RPC for sub-200ms performance.
    """
    if not state.get("law_delta"):
        return state
        
    try:
        # Generate Vector for the Delta (The 768 Handshake)
        law_emb = get_text_embedding(state["law_delta"])
        
        # 🟢 PERFORMANCE FIX: Offload Vector Search to the Database Kernel
        # Uses the HNSW index and <=> operator natively.
        res = supabase.rpc("match_corporate_policies", {
            "query_embedding": law_emb,
            "match_threshold": 0.5, # Configurable strictness
            "match_count": 3,
            "target_department": state["department"]
        }).execute()
        
        top_sops = res.data
        if not top_sops:
            state["drift_detected"] = False
            state["relevant_sops"] = []
            return state
            
        state["relevant_sops"] = [{"id": s["id"], "policy_name": s["policy_name"], "content": s["content"]} for s in top_sops]
        
        # Reasoning Trace with Gemini
        model = genai.GenerativeModel('gemini-1.5-pro')
        sops_context = "\n\n".join([f"SOP: {s['policy_name']}\nContent: {s['content']}" for s in top_sops])
        
        prompt = f"""You are the Elite Corporate Compliance Auditor.
Compare the NEW REGULATORY DELTA against our existing SOPs.

NEW REGULATORY DELTA (Law ID: {state['law_id']}):
Title: {state['law_title']}
Section: {state['law_section']}
---
{state['law_delta']}
---

EXISTING SOPS:
{sops_context}
---

Your task: Identify if existing SOPs are non-compliant.
Output ONLY strict JSON:
{{
    "drift_detected": true/false,
    "drift_details": [
        {{
            "sop_name": "Name",
            "non_compliant_section": "Text",
            "reasoning": "CITE Title and Section."
        }}
    ]
}}
"""
        response = model.generate_content(prompt)
        raw_text = response.text.strip().replace("```json", "").replace("```", "")
        
        result = json.loads(raw_text)
        state["drift_detected"] = result.get("drift_detected", False)
        state["drift_details"] = result.get("drift_details") or []
        
    except Exception as e:
        print(f"Auditor Performance Error: {e}")
        state["drift_detected"] = False
        state["drift_details"] = []
        
    return state
