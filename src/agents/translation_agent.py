from src.agents.states.invoice_state import InvoiceProcessingState
from langchain_cohere import ChatCohere
from langchain_huggingface import HuggingFaceEmbeddings
import numpy as np
from dotenv import load_dotenv
import pycountry

EMBEDDING_MODEL = "all-MiniLM-L6-v2"



# Load environment variables from .env file
load_dotenv()

# Initialize the Cohere client
try:
    llm = ChatCohere(model='command-a-03-2025')
except Exception as e:
    print(f"Error initializing Cohere client: {e}")
    print("Please make sure you have set the COHERE_API_KEY environment variable.")
    llm = None

def get_full_language_name(alpha_2_code: str) -> str:
    """Converts a 2-letter language code (e.g., 'en') to its full name (e.g., 'English')."""
    try:
        return pycountry.languages.get(alpha_2=alpha_2_code).name
    except (AttributeError, KeyError):
        return "Unknown"
    
def cosine_similarity(v1, v2):
    dot_product = np.dot(v1, v2)
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)
    return dot_product / (norm_v1 * norm_v2)

def translate_invoice_data(state: InvoiceProcessingState) -> dict:
    """
    Translates the extracted text to English if it's not already in English,
    using the Cohere LLM.
    """
    print("Executing translation agent.")
    
    if not llm:
        return {"status": "Translation Failed: Cohere client not initialized"}

    if not state.extracted_text:
        print("No extracted text to translate.")
        return {}

    # The extractor agent now provides the language code in the 'language' field.
    lang_code = state.language or "en" # Default to English if not provided
    full_lang_name = get_full_language_name(lang_code)
    
    print(f"Language detected: {full_lang_name} ({lang_code})")

    if lang_code.lower() != 'en':
        print(f"Translating text from {full_lang_name} to English.")
        try:
            prompt = f"Detect the text and translate the following text to English:\n\n{state.extracted_text}"
            response = llm.invoke(prompt)
            translated_text = response.content
            
            print("Successfully translated text.")
            #Calculate translation confidence ( by using the semantic similarity between source and translation )
            similarity_score = 0.0
            try:
                embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
                embed_source = embeddings.embed_query(state.extracted_text)
                embed_translation = embeddings.embed_query(translated_text)
                # Calculate semantic similarity
                similarity_score = cosine_similarity(embed_source, embed_translation)
                print(f"\nSource: '{state.extracted_text}'")
                print(f"Translation/Paraphrase: '{translated_text}'")
                print(f"Similarity Score (Confidence Proxy): {similarity_score:.4f}")
            except Exception as e:
                print(f"Error initializing HuggingFace embeddings: {e}")
                embeddings = None
            
            return {
                "extracted_text": translated_text,
                "language": full_lang_name, # Overwrite with full name
                "translation_confidence": similarity_score 
            }
        except Exception as e:
            print(f"An error occurred during translation with Cohere: {e}")
            return {"status": "Translation Failed: LLM Error"}
    else:
        print("Text is already in English. No translation needed.")
        return {
            "language": full_lang_name, # Ensure full name is set
            "translation_confidence": 1.0
        }
    
