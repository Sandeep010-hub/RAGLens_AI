from langgraph.graph import StateGraph, END
from app.agents.state import ComplianceState
from app.agents.watchman_agent import watchman_node
from app.agents.auditor_agent import auditor_node
from app.services.drafting_service import draftsman_node
from app.agents.critic_agent import critic_node

def build_audit_graph():
    """
    Compiles the directed acyclic graph (DAG) for Regulatory Drift Audits.
    Flow: Watchman -> Auditor -> (If Drift) -> Draftsman -> END
    """
    workflow = StateGraph(ComplianceState)
    
    # Register Elite Agents
    workflow.add_node("watchman", watchman_node)
    workflow.add_node("auditor", auditor_node)
    workflow.add_node("draftsman", draftsman_node)
    workflow.add_node("critic", critic_node)
    
    # Establish Intelligence Pipeline
    workflow.add_edge("watchman", "auditor")
    
    # Conditional Gateway: Only draft a new policy if drift is absolutely verified AND we have precise targets.
    def route_auditor(state: ComplianceState):
        if state.get("drift_detected") and len(state.get("drift_details", [])) > 0:
            return "draftsman"
        return END
        
    workflow.add_conditional_edges(
        "auditor",
        route_auditor,
        {
            "draftsman": "draftsman",
            END: END
        }
    )
    workflow.add_edge("draftsman", "critic")
    
    # Validation Loop: The Critic must approve the policy content.
    # If the Critic detects a hallucination, we force a re-draft with the Critic's feedback.
    def route_critic(state: ComplianceState):
        if state.get("hallucination_detected"):
            return "draftsman"
        return END
        
    workflow.add_conditional_edges(
        "critic",
        route_critic,
        {
            "draftsman": "draftsman",
            END: END
        }
    )
    
    workflow.set_entry_point("watchman")
    return workflow.compile()

# Singleton graph orchestrator
audit_app = build_audit_graph()
