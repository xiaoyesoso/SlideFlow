import fitz  # PyMuPDF
import os

def extract_text_from_pdf(pdf_path):
    """
    Extracts all text from a PDF file.
    """
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file not found at {pdf_path}")
        return ""
    
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        print(f"Error extracting text from PDF {pdf_path}: {e}")
        return ""

def extract_text_from_pdfs(pdf_paths):
    """
    Extracts text from multiple PDF files and returns a combined string.
    """
    combined_text = ""
    for path in pdf_paths:
        text = extract_text_from_pdf(path)
        if text:
            filename = os.path.basename(path)
            combined_text += f"\n--- 来自文件: {filename} ---\n{text}\n"
    return combined_text
