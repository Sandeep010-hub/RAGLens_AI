from app.core.supabase_client import supabase
from app.agents.state import ComplianceState

def watchman_node(state: ComplianceState) -> ComplianceState:
    """
    The Watchman Agent.
    Strictly monitors the `active_legal_docs` view (or `legal_corpus` fallback) for new entries. 
    Identifies the 'Delta'.
    """
    law_id = state.get("law_id")
    
    try:
        if not law_id:
            # First attempt to query the dynamic View you created representing active docs
            res = supabase.table("active_legal_docs").select("*").order("created_at", desc=True).limit(1).execute()
            
            # Fallback directly to legal_corpus if the View is empty or unmatched. 
            # Notice we do NOT query `.eq("is_active", True)` preventing the 42P17 immutable crash.
            if not res.data:
                res = supabase.table("legal_corpus").select("*").order("created_at", desc=True).limit(1).execute()
        else:
            res = supabase.table("legal_corpus").select("*").eq("id", law_id).execute()
            
        if not res.data:
            return state
            
        law = res.data[0]
        
        state["law_id"] = law["id"]
        state["law_delta"] = law["content"]
        state["law_title"] = law["title"]
        
        # Safely extract dynamic JSONB section metadata
        metadata = law.get("metadata", {})
        if isinstance(metadata, str):
            import json
            metadata = json.loads(metadata)
        state["law_section"] = metadata.get("h2_section", "General") if isinstance(metadata, dict) else "General"
        
    except Exception as e:
        print(f"Watchman Structural Error: {e}")
        
    return state
