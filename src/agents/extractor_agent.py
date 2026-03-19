import os
from src.agents.states.invoice_state import InvoiceProcessingState
from pypdf import PdfReader
import docx
import easyocr
import re
import json
from functools import lru_cache

# Use lru_cache to initialize and cache the readers, so they are only created once.
@lru_cache(maxsize=None)
def get_latin_reader():
    """Initializes and returns the EasyOCR reader for Latin-based languages."""
    print("Initializing EasyOCR Latin reader...")
    return easyocr.Reader(['en', 'de', 'es', 'fr'])

@lru_cache(maxsize=None)
def get_chinese_reader():
    """Initializes and returns the EasyOCR reader for Chinese and English."""
    print("Initializing EasyOCR Chinese reader...")
    return easyocr.Reader(['ch_sim', 'en'])

def extract_text_from_pdf(path: str) -> str:
    """Extracts text from a PDF file."""
    text = ""
    try:
        pdf_reader = PdfReader(path)
        for page in pdf_reader.pages:
            text += page.extract_text() or ""
    except Exception as e:
        print(f"Error reading PDF {path}: {e}")
    return text

def extract_text_from_docx(path: str) -> str:
    """Extracts text from a DOCX file."""
    text = ""
    try:
        doc = docx.Document(path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        print(f"Error reading DOCX {path}: {e}")
    return text

def extract_text_from_image(path: str, language: str) -> str:
    """Extracts text from an image file using the appropriate EasyOCR reader."""
    text = ""
    try:
        if language == 'ch_sim':
            reader = get_chinese_reader()
        else:
            reader = get_latin_reader()
            
        result = reader.readtext(path)
        for detection in result:
            text += detection[1] + " "
    except Exception as e:
        print(f"Error reading image {path} with EasyOCR: {e}")
    return text

def extract_invoice_data(state: InvoiceProcessingState) -> dict:
    """
    Extracts text from an invoice file and language from metadata.
    """
    print(f"Executing extraction agent for {state.invoice_path}.")
    file_path = state.invoice_path

    # Extract invoice name and meta data
    # Removes timestamps and other artifacts from the filename.
    clean_invoice_name = re.sub(r'\s\d{1,2}\.\d{2}\.\d{2}(?:\s[AP]M)?', '', os.path.basename(file_path))
    cleaned_invoice_path = os.path.join(os.path.dirname(file_path), clean_invoice_name)

    base_name = os.path.splitext(cleaned_invoice_path)[0]
    meta_path = f"{base_name}.meta.json"

    meta_data = None
    if os.path.exists(meta_path):
        try:
            with open(meta_path, 'r') as f:
                meta_data = json.load(f)
            print(f"Loaded metadata for {cleaned_invoice_path} from {meta_path}")
        except json.JSONDecodeError:
            print(f"Error: Could not decode JSON from {meta_path}")
    else:
        print(f"No metadata file found for {cleaned_invoice_path} at {meta_path}")

    # Fetch user id from the path
    user_id = None
    path_components = cleaned_invoice_path.split(os.sep)
    
    # Access the second-to-last element using list indexing [-2]
    if len(path_components) >= 2:
        user_id = path_components[-2]
    
    # Process invoice file based on its extension
    _, file_extension = os.path.splitext(cleaned_invoice_path.lower())
    
    # Default to 'en' if no language is specified in metadata
    language = (meta_data or {}).get('language', 'en')
    print(f"Language for extraction: {language}")

    extracted_text = ""
    if file_extension == '.pdf':
        extracted_text = extract_text_from_pdf(file_path)
    elif file_extension == '.docx':
        extracted_text = extract_text_from_docx(file_path)
    elif file_extension in ['.png', '.jpg', '.jpeg']:
        extracted_text = extract_text_from_image(file_path, language)
    else:
        print(f"Unsupported file type: {file_extension}")
        return {"status": "Extraction Failed: Unsupported File Type"}

    if not extracted_text:
        print(f"Could not extract text from {file_path}.")
        return {"status": "Extraction Failed: No Text Found"}

    print(f"Extracted text from {file_path}.")

    return {
        "extracted_text": extracted_text,
        "language": language,
        "meta_data": meta_data,
        "invoice_name": clean_invoice_name,
        "user_id": user_id
    }