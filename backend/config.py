"""
Configuration settings for Azure services and application
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Azure Document Intelligence (formerly Form Recognizer)
DOCUMENT_INTELLIGENCE_ENDPOINT = os.getenv(
    "DOCUMENT_INTELLIGENCE_ENDPOINT",
    "https://<your-region>.api.cognitive.microsoft.com/"
)
DOCUMENT_INTELLIGENCE_KEY = os.getenv("DOCUMENT_INTELLIGENCE_KEY", "")

# Azure AI Foundry / OpenAI
AZURE_OPENAI_ENDPOINT = os.getenv(
    "AZURE_OPENAI_ENDPOINT",
    "https://<your-resource>.openai.azure.com/"
)
AZURE_OPENAI_KEY = os.getenv("AZURE_OPENAI_KEY", "")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")
AZURE_OPENAI_API_VERSION = os.getenv(
    "AZURE_OPENAI_API_VERSION", "2024-02-15-preview")

# Application settings
UPLOADS_DIRECTORY = "uploads"
JSON_EXPORT_DIRECTORY = "exports"
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/jpg", "image/webp"]

# Ensure directories exist
os.makedirs(UPLOADS_DIRECTORY, exist_ok=True)
os.makedirs(JSON_EXPORT_DIRECTORY, exist_ok=True)
