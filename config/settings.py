import os
from dotenv import load_dotenv

load_dotenv()

GITLAB_API_BASE_URL = os.getenv("GITLAB_API_BASE_URL")
GITLAB_PROJECT_ID = os.getenv("GITLAB_PROJECT_ID")
GITLAB_PROJECT_TOKEN = os.getenv("GITLAB_PROJECT_TOKEN")

LLM_PROVIDERS = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "ollama": ("http://127.0.0.1:11434/v1", None),
    "deftrouter": ("https://api.deftrouter.com/v1", "DEFTROUTER_API_KEY"),
}

HEADERS = {
    "PRIVATE-TOKEN": GITLAB_PROJECT_TOKEN
}
