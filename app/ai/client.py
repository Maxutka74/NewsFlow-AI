import logging

from google import genai
from google.genai.errors import APIError

from app.ai.exceptions import EmptyResponseError
from app.core.config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)

class GeminiClient:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = GEMINI_MODEL

    async def generate(self, prompt: str) -> str:
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
            )

            if not response.text:
                raise EmptyResponseError("Gemini returned an empty response")

            return response.text

        except APIError as exc:
            logger.error("Gemini API error: status=%s", exc.code)
            raise

        except EmptyResponseError:
            logger.exception("Gemini returned an empty response")
            raise

    async def close(self) -> None:
        await self.client.aio.aclose()

    async def __aenter__(self) -> "GeminiClient":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()