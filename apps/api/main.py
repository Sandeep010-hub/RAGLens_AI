from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import ingest, audit

app = FastAPI(title="ReguLens API - Phase 3 Agentic Auditor", version="1.0.0")

# Security/CORS Configuration for Next.js Interoperability
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"], # NextJS target config
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core Legal Ingestion & Auditing Routes
app.include_router(ingest.router, prefix="/v1/ingest", tags=["Enterprise Vision RAG"])
app.include_router(audit.router, prefix="/v1/audit", tags=["Agentic Auditor"])

@app.get("/")
def health_check():
    return {
        "status": "ok", 
        "engine": "ReguLens AI Engine",
        "phase": 2
    }
