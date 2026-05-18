import httpx
from pydantic import BaseModel
import json
from app.core.config import settings

class OllamaClient:
    def __init__(self):
        self.base_url = settings.ollama_url
        self.client = httpx.AsyncClient(timeout=120.0)

    async def generate(self, model: str, prompt: str, system: str = "") -> str:
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system,
            "stream": False
        }
        try:
            response = await self.client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            print(f"Ollama generation failed: {e}")
            return ""

    async def chat(self, model: str, messages: list) -> str:
        payload = {
            "model": model,
            "messages": messages,
            "stream": False
        }
        try:
            response = await self.client.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")
        except Exception as e:
            print(f"Ollama chat failed: {e}")
            return ""

    async def generate_json(self, model: str, prompt: str, system: str = "") -> dict:
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system,
            "format": "json",
            "stream": False
        }
        try:
            response = await self.client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            return json.loads(data.get("response", "{}"))
        except Exception as e:
            print(f"Ollama json generation failed: {e}")
            return {}

ollama_client = OllamaClient()
