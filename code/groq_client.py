import os
import json
import asyncio
from typing import Type, Any, Dict, List
from pydantic import BaseModel
from groq import AsyncGroq
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

from code.config import Config

# Initialize Groq async client
client = AsyncGroq(api_key=Config.GROQ_API_KEY)

# Concurrency semaphore to prevent hammering the API and hitting RPM limits
api_semaphore = asyncio.Semaphore(1)

class TokenTracker:
    def __init__(self):
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_calls = 0

    def add(self, input_tokens: int, output_tokens: int):
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_calls += 1

    def summary(self) -> Dict[str, int]:
        return {
            "calls": self.total_calls,
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens
        }

# Global token tracker
tracker = TokenTracker()

@retry(
    stop=stop_after_attempt(Config.MAX_RETRIES),
    wait=wait_exponential(multiplier=1, min=2, max=60),
    # Retry on specific Groq rate limit/internal errors if possible, but Exception covers it for now
    retry=retry_if_exception_type(Exception)
)
async def call_groq_structured(
    model: str,
    system_prompt: str,
    user_content: List[Dict[str, Any]],
    response_schema: Type[BaseModel]
) -> BaseModel:
    """
    Calls Groq API asynchronously, enforces JSON mode with the requested schema,
    tracks tokens, and handles rate limiting / retries.
    """
    async with api_semaphore:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=Config.TEMPERATURE,
        )

        # Track tokens
        usage = response.usage
        if usage:
            tracker.add(usage.prompt_tokens, usage.completion_tokens)

        # Parse output into Pydantic model
        raw_json = response.choices[0].message.content
        print(f"\n[DEBUG GroqClient] Raw JSON for {model}:\n{raw_json}\n")
        return response_schema.model_validate_json(raw_json)

def get_token_summary():
    return tracker.summary()
