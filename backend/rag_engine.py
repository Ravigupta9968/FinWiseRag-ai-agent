import os
import re
import pdfplumber
from langchain_core.documents import Document 
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from hybrid import bm25_search, reciprocal_rank_fusion
from pdf_text import extract_page_text

embedding_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
SCORE_THRESHOLD = 1.3  # score kam = match achha

# Batch PDF Processing Function
def process_batch_pdfs(file_paths, index_dir):
    """
    Accepts a LIST of file paths, reads all of them, and builds a single merged index.
    """
    try:
        all_documents = []
        total_pages = 0
        
        for file_path in file_paths:
            filename = os.path.basename(file_path)

            with pdfplumber.open(file_path) as pdf:
                total_pages += len(pdf.pages)
                for page_number, page in enumerate(pdf.pages, start=1):
                    text = extract_page_text(page)
                    if text and text.strip():
                        all_documents.append(Document(
                            page_content=text,
                            metadata={"source": filename, "page": page_number},
                        ))

        if not all_documents:
            return False, "No valid text found in any uploaded PDF."

        # metadata injection
        metadata_text = f"""
        [SYSTEM METADATA]
        - Total Files Indexed: {len(file_paths)}
        - Total Pages: {total_pages}
        - Filenames: {", ".join([os.path.basename(f) for f in file_paths])}
        """
        all_documents.append(Document(page_content=metadata_text, metadata={"source": "System Metadata"}))

        # Chunking & Indexing
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=400)
        chunks = text_splitter.split_documents(all_documents)

        vector_store = FAISS.from_documents(chunks, embedding_model)
        os.makedirs(index_dir, exist_ok=True)
        vector_store.save_local(index_dir)
        
        return True, f"Successfully indexed {len(file_paths)} documents!"
        
    except Exception as e:
        print(f"Error processing batch: {e}")
        return False, str(e)

OVERVIEW = re.compile(r"summar|overview|main points|key points|outline", re.I)


def sample_chunks(index_dir, n=8):
    """Evenly spaced chunks across the whole document."""
    db = FAISS.load_local(index_dir, embedding_model, allow_dangerous_deserialization=True)
    chunks = [d for d in db.docstore._dict.values() if d.metadata.get("page")]
    chunks.sort(key=lambda d: (d.metadata.get("source", ""), d.metadata["page"]))
    if len(chunks) <= n:
        return chunks
    step = len(chunks) / n
    return [chunks[int(i * step)] for i in range(n)]

# Context Retrieval Function same rahega
def get_answer_context(query, index_dir, threshold=SCORE_THRESHOLD):
    try:
        if OVERVIEW.search(query):
            return "\n\n".join(
                f"[File: {d.metadata.get('source')} | Page: {d.metadata.get('page')}]\n{d.page_content}"
                for d in sample_chunks(index_dir, 8)
           )
        db = FAISS.load_local(index_dir, embedding_model, allow_dangerous_deserialization=True)
        dense = db.similarity_search_with_score(query, k=20)

        score = dense[0][1]
        print(f"QUERY: {query} | BEST SCORE: {score:.3f}")
        if threshold is not None and score > threshold:
            return ""

        all_chunks = list(db.docstore._dict.values())
        docs = reciprocal_rank_fusion(
            [[doc for doc, _ in dense], bm25_search(query, all_chunks, k=20)]
        )

        return "\n\n".join(
            f"[File: {doc.metadata.get('source', 'Unknown')} | Page: {doc.metadata.get('page', '-')}]\n{doc.page_content}"
            for doc in docs
        )
    except Exception as e:
        print(f"Retrieval Error: {e}")
        return ""