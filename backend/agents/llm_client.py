"""
llm_client.py
Central Ollama client. All agents import from here.
Swap model or host in one place and it propagates everywhere.
"""

import os
from ollama import Client
from dotenv import load_dotenv
from utils.logging_utils import Colors, get_logger, configure_logging 
import traceback

configure_logging()
logger = get_logger(__name__)

load_dotenv()

logger.info(f"{Colors.HEADER}Creating Ollama Cloud Client{Colors.ENDC}")

try:
    client = Client(
        host="https://ollama.com",
        headers={"Authorization": "Bearer " + os.environ.get("OLLAMA_API_KEY", "")}
    )
    logger.info(f"{Colors.HEADER}Ollama Cloud Client created successfully!{Colors.ENDC}")
except Exception as e:
    traceback.print_exc()
    logger.info(f"{Colors.FAIL}Ollama Cloud Client Failed to be created{Colors.ENDC}")

# Model used across all agents — change once here to update everything
MODEL = "gpt-oss:120b"


def chat(system: str, prompt: str) -> str:
    """
    Simple wrapper around client.chat.
    Returns the response content as a plain string.
    """
    response = client.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt}
        ]
    )
    return response["message"]["content"].strip()