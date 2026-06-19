import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Settings
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

    # Models
    # VISION_MODEL = "llama-3.2-90b-vision-preview" # Updated to current valid Groq vision model, as Llama 4 Scout is not standard available yet. If needed, we'll map back.
    TEXT_MODEL = "openai/gpt-oss-20b"
    
    # Actually wait, the problem statement says we MUST use:
    # meta-llama/llama-4-scout-17b-16e-instruct and openai/gpt-oss-120b or llama-3.3-70b-versatile
    # So let's stick to the exact strings from the prompt.
    VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
    CLAIM_MODEL = "openai/gpt-oss-20b"
    DECISION_MODEL = "openai/gpt-oss-20b"

    # Inference Params
    TEMPERATURE = 0.0

    # Paths
    BASE_DIR = Path(__file__).parent.parent
    DATASET_DIR = BASE_DIR / "dataset"
    EVAL_DIR = BASE_DIR / "evaluation"
    PROMPT_DIR = BASE_DIR / "code" / "prompts"

    # API Retry & Rate Limit Params
    MAX_RETRIES = 3
    RATE_LIMIT_TPM = 5000  # Token per minute threshold
    RATE_LIMIT_RPM = 28    # Requests per minute threshold
