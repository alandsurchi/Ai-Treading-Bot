import httpx
import json
import logging
import re
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self):
        self.base_url = settings.ollama_url
        self.client = httpx.AsyncClient(timeout=float(settings.ollama_timeout_seconds))

    async def generate(self, model: str, prompt: str, system: str = "", temperature: float | None = None) -> str:
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {"temperature": temperature if temperature is not None else settings.ollama_temperature},
        }
        try:
            response = await self.client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")
        except Exception as e:
            logger.warning("Ollama generate failed: %s", e)
            return ""

    async def chat(self, model: str, messages: list, temperature: float | None = None) -> str:
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature if temperature is not None else settings.ollama_temperature},
        }
        try:
            response = await self.client.post(f"{self.base_url}/api/chat", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")
        except Exception as e:
            logger.warning("Ollama chat failed: %s", e)
            return ""

    async def generate_json(self, model: str, prompt: str, system: str = "", temperature: float | None = None) -> dict:
        # Try strict JSON first; if parsing fails, try fallbacks: plain text then extract JSON substring
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system,
            "format": "json",
            "stream": False,
            "options": {"temperature": temperature if temperature is not None else settings.ollama_temperature},
        }

        try:
            response = await self.client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            text = data.get("response", "")
            try:
                return json.loads(text or "{}")
            except Exception:
                # fallback: try to extract JSON block from text
                m = re.search(r"(\{[\s\S]*\})", text)
                if m:
                    try:
                        return json.loads(m.group(1))
                    except Exception:
                        logger.debug("Failed to parse extracted JSON from Ollama response")
                # if strict format failed, try non-json generate
        except Exception as e:
            logger.warning("Ollama JSON generate failed: %s", e)

        # Fallback: plain text generation and attempt to parse
        try:
            alt = await self.generate(model, prompt, system=system, temperature=temperature)
            m = re.search(r"(\{[\s\S]*\})", alt)
            if m:
                try:
                    return json.loads(m.group(1))
                except Exception:
                    logger.debug("Fallback parse failed for extracted JSON")
            # As last resort, return wrapped text
            return {"response": alt}
        except Exception as e:
            logger.warning("Ollama fallback generate failed: %s", e)
            return {}


ollama_client = OllamaClient()
