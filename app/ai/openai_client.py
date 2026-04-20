import time

from openai import OpenAI
from openai import RateLimitError, APIConnectionError, APITimeoutError

from app.config import get_settings

settings = get_settings()


class OpenAIClient:
    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        self.client = OpenAI(api_key=settings.openai_api_key)

    def generate_text(self, prompt: str, retries: int = 3) -> str:
        last_error = None
        for attempt in range(1, retries + 1):
            try:
                response = self.client.responses.create(
                    model=settings.openai_model,
                    input=prompt,
                    temperature=0.7,
                )
                return response.output_text.strip()
            except (RateLimitError, APIConnectionError, APITimeoutError) as exc:
                last_error = exc
                if attempt < retries:
                    time.sleep(attempt * 2)
                    continue
                raise
        raise RuntimeError(f"OpenAI generation failed: {last_error}")
