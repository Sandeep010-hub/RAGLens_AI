from typing import List, Dict

def context_aware_chunk(markdown_text: str, max_chars: int = 1500) -> List[Dict[str, str]]:
    """
    Splits the Markdown into 'Context-Aware Chunks'. 
    Forces each chunk to inherit its parent H1 and H2 headers to drastically reduce semantic drift
    during HNSW Vector Search.
    """
    lines = markdown_text.split('\n')
    chunks = []
    current_h1 = "Unknown Gazette Title"
    current_h2 = "General Provisions"
    
    current_chunk_lines = []
    current_length = 0
    
    def finalize_chunk():
        nonlocal current_chunk_lines, current_length
        if not current_chunk_lines:
            return
        chunk_text = "\n".join(current_chunk_lines).strip()
        if not chunk_text:
            return
            
        # The true magic: prepend headers natively into the string to ensure the Vector Embedding
        # understands precisely which law/section it belongs to.
        contextual_text = f"Title: {current_h1}\nSection: {current_h2}\n\n{chunk_text}"
        
        chunks.append({
            "text": contextual_text,
            "raw_text": chunk_text,
            "h1": current_h1,
            "h2": current_h2
        })
        current_chunk_lines = []
        current_length = 0

    for line in lines:
        stripped_line = line.strip()
        
        if stripped_line.startswith('# '):
            finalize_chunk()
            current_h1 = stripped_line.replace('# ', '').strip()
            current_h2 = "General Provisions" # Reset H2 upon a new Title
            continue
            
        if stripped_line.startswith('## '):
            finalize_chunk()
            current_h2 = stripped_line.replace('## ', '').strip()
            continue
            
        current_chunk_lines.append(line)
        current_length += len(line) + 1
        
        # Split purely on paragraph boundaries to respect natural language flow.
        if current_length >= max_chars and stripped_line == "":
            finalize_chunk()
            
    finalize_chunk() # Capture any stragglers
    return chunks
