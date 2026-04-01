-- Phase 3: The Vector Offloader
-- Purpose: Offloads high-dimensional semantic search from the Python runtime to 
-- the Postgres kernel using the <=> (cosine distance) operator.

CREATE OR REPLACE FUNCTION public.match_corporate_policies (
  query_embedding VECTOR(768),
  match_threshold FLOAT,
  match_count INT,
  target_department TEXT
)
RETURNS TABLE (
  id UUID,
  policy_name TEXT,
  content TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER -- Essential for RLS bypass during internal agentic auditing
AS $$
BEGIN
  RETURN QUERY
  SELECT
    v.id,
    v.policy_name,
    v.content,
    1 - (v.embedding <=> query_embedding) AS similarity
  FROM public.corporate_vault v
  WHERE v.department = target_department
    AND 1 - (v.embedding <=> query_embedding) > match_threshold
  ORDER BY v.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
