from supabase import create_client, Client
from app.core.config import settings

# Initialize Supabase client using Service Role Key.
# CRITICAL: This bypasses RLS dynamically to allow our FastAPI ingestion workflow
# to write administrative embeddings directly to the Vector DB without exposing security.
supabase: Client = create_client(
    settings.NEXT_PUBLIC_SUPABASE_URL, 
    settings.SUPABASE_SERVICE_ROLE_KEY
)
