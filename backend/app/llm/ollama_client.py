
import httpx

from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL


class OllamaClient:

    def __init__(self):
        self.base_url = OLLAMA_BASE_URL.rstrip("/")
        self.model = OLLAMA_MODEL

    async def check_connection(self):
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{self.base_url}/api/tags"
            )
            response.raise_for_status()
            return response.json()


    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format=None,
    ):

        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
        }

        if response_format is not None:
            payload["format"] = response_format

        async with httpx.AsyncClient(timeout=300) as client:

            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )

            response.raise_for_status()

        return response.json()["message"]["content"]



ollama_client = OllamaClient()
