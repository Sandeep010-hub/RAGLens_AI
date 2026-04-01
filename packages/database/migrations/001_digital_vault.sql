-- Phase 1: The Digital Vault
-- Purpose: Establishes the core tables for active auditing against regulatory drift.
-- Enables high-dimensional semantic search and enforces strict temporal metadata.

-- 1. Enable Required Extensions
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Table: legal_corpus
-- The Single Source of Truth for regulations, gazettes, and official circulars.
CREATE TABLE IF NOT EXISTS public.legal_corpus (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title TEXT NOT NULL,
    document_type TEXT NOT NULL, -- e.g., 'Gazette', 'Circular', 'Master Direction'
    authority TEXT NOT NULL, -- e.g., 'RBI', 'SEBI', 'Ministry of Finance'
    content TEXT NOT NULL, -- Raw structured Markdown/Text from Phase 2 processing
    embedding VECTOR(768), -- 768 dimensions for Gemini's text-embedding models
    effective_date DATE NOT NULL,
    expiry_date DATE, -- NULL means indefinitely active until repealed
    is_active BOOLEAN GENERATED ALWAYS AS (
        (effective_date <= CURRENT_DATE) AND 
        (expiry_date IS NULL OR expiry_date >= CURRENT_DATE)
    ) STORED,
    metadata JSONB DEFAULT '{}'::jsonb, -- Stores section IDs, source links for reasoning traces
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Table: corporate_vault
-- The internal SOPs, playbooks, and policies mapped against regulations.
CREATE TABLE IF NOT EXISTS public.corporate_vault (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    department TEXT NOT NULL, -- e.g., 'Compliance', 'Risk', 'Operations'
    policy_name TEXT NOT NULL,
    content TEXT NOT NULL, -- Internal Standard Operating Procedure content
    embedding VECTOR(768), -- For symmetric semantic search against the legal_corpus
    version VARCHAR(50) NOT NULL, -- Essential to track SOP version drifts
    metadata JSONB DEFAULT '{}'::jsonb, -- e.g., Process owners, last_reviewed_by
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 4. Indexing for High-Performance Semantic Search
-- Using HNSW (Hierarchical Navigable Small World) with cosine distance.
CREATE INDEX IF NOT EXISTS legal_corpus_embedding_idx ON public.legal_corpus USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS corporate_vault_embedding_idx ON public.corporate_vault USING hnsw (embedding vector_cosine_ops);

-- 5. Strict Row Level Security (RLS) Implementation
ALTER TABLE public.legal_corpus ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.corporate_vault ENABLE ROW LEVEL SECURITY;

-- Policy: legal_corpus (Read)
-- Only Authenticated Users (users holding valid JWTs) can read active laws.
-- Service Role (FastAPI backend) automatically bypasses this to read/write everything.
CREATE POLICY "Allow authenticated read to active legal corpus"
    ON public.legal_corpus
    FOR SELECT
    TO authenticated
    USING (is_active = true);

-- Policy: corporate_vault (Read)
-- Authenticated users can read the corporate SOPs.
CREATE POLICY "Allow authenticated read to corporate vault"
    ON public.corporate_vault
    FOR SELECT
    TO authenticated
    USING (true);

-- NOTE: We explicitly DO NOT create INSERT/UPDATE/DELETE policies for authenticated users.
-- Only the FastAPI ingestion orchestrator (using SUPABASE_SERVICE_ROLE_KEY) can modify these tables. This enforces zero-tamper security.

-- 6. Utility Functions & Triggers for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
   NEW.updated_at = NOW();
   RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER trg_update_legal_corpus_updated_at
BEFORE UPDATE ON public.legal_corpus
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_update_corporate_vault_updated_at
BEFORE UPDATE ON public.corporate_vault
FOR EACH ROW
EXECUTE FUNCTION update_updated_at_column();
