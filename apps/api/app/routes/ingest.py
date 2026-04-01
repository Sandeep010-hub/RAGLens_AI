from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from typing import Optional
from datetime import date
from app.services.vision_service import extract_markdown_from_pdf, get_text_embedding
from app.services.chunking_service import context_aware_chunk
from app.core.supabase_client import supabase

router = APIRouter()

@router.post("/legal")
async def ingest_legal_document(
    title: str = Form(...),
    document_type: str = Form(...),
    authority: str = Form(...),
    effective_date: date = Form(...),
    expiry_date: Optional[date] = Form(None),
    file: UploadFile = File(...)
):
    """
    POST /v1/ingest/legal
    Handles PDF ingestion, Multimodal Markdown extraction & Context-Aware Chunking.
    Executes 'The 768 Handshake' embedding layer right before saving to Supabase.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    try:
        # 1. Parse Bytes efficiently without dropping to disk to preserve disk I/O
        pdf_bytes = await file.read()
        
        # 2. Extract structured Markdown via Gemini 1.5 Pro + PyMuPDF
        full_markdown = extract_markdown_from_pdf(pdf_bytes)
        
        # 3. Securely chunk it preserving all legal hierarchy
        chunks = context_aware_chunk(full_markdown)
        
        if not chunks:
            raise HTTPException(status_code=500, detail="Failed to chunk the document adequately.")
            
        # 4. Create the '768 Handshake' Embeddings & Store natively
        inserted_records = []
        for index, chunk in enumerate(chunks):
            # 768 Dimensional conversion
            chunk_embedding = get_text_embedding(chunk["text"])
            
            data = {
                "title": title,
                "document_type": document_type,
                "authority": authority,
                "content": chunk["text"], 
                "embedding": chunk_embedding, 
                "effective_date": effective_date.isoformat(),
                "expiry_date": expiry_date.isoformat() if expiry_date else None,
                "metadata": {
                    "source_filename": file.filename,
                    "chunk_index": index,
                    "h1_title": chunk["h1"],
                    "h2_section": chunk["h2"]
                }
            }
            
            # Using Supabase Service Role configuration to slice through RLS dynamically
            response = supabase.table("legal_corpus").insert(data).execute()
            inserted_records.extend(response.data)
            
        return {
            "status": "success",
            "message": f"Ingested '{file.filename}' into {len(chunks)} contextual chunks.",
            "total_records_inserted": len(inserted_records)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
