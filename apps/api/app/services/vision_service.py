import fitz  # PyMuPDF
import google.generativeai as genai
from typing import List
from app.core.config import settings
import io
import time
from PIL import Image

# Initialize Gemini Client
genai.configure(api_key=settings.GEMINI_API_KEY)

VISION_PROMPT = """You are a Legal Document Architect specialized in Indian Government Gazettes (RBI/SEBI). Analyze this document image and output strict GitHub-flavored Markdown.

Identify and format all Headers (H1 for Title, H2 for Sections, H3 for Clauses).

Reconstruct all Tables with perfect cell alignment.

Extract metadata: Document Date, Circular Number, and the Authority (e.g., RBI).

If a paragraph refers to another section (e.g., "supersedes Circular X"), highlight it as a [REFERENCE]."""

def extract_markdown_from_pdf(pdf_bytes: bytes) -> str:
    """Uses PyMuPDF to convert PDF pages to high-res images and passes them to Gemini 1.5 Pro."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    model = genai.GenerativeModel('gemini-1.5-pro')
    
    full_markdown = []
    max_retries = 3 # Handling Rate Limiting Robustly
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # High-res JPEG
        img_data = pix.tobytes("jpeg")
        img = Image.open(io.BytesIO(img_data))
        
        for attempt in range(max_retries):
            try:
                # Multimodal Inference: Generating strictly formatted Markdown from the visual Gazette
                response = model.generate_content([VISION_PROMPT, img])
                full_markdown.append(response.text)
                time.sleep(2) # Backoff cadence to respect standard rate boundaries
                break
            except Exception as e:
                if attempt == max_retries - 1:
                    raise Exception(f"Failed to process page {page_num} after {max_retries} attempts. API Error: {str(e)}")
                time.sleep(2 ** attempt) # Exponential backoff for 429 errors
                
    return "\n\n---\n\n".join(full_markdown)

def get_text_embedding(text: str) -> List[float]:
    """Retrieves 768-dimensional embedding ('The 768 Handshake') from text-embedding-004."""
    result = genai.embed_content(
        model="models/text-embedding-004",
        content=text,
        task_type="retrieval_document"
    )
    return result['embedding']
