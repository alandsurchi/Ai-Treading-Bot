"""
Test Ollama WITHOUT format=json to see raw output.
"""
import asyncio
import httpx

async def test_ollama():
    prompt = """You are an AI trading bot. A buy signal was detected for EURUSD H1 with 72% confidence.
Should we execute? Reply ONLY with JSON like: {"action": "buy", "confidence": 72, "rationale": "..."}"""

    payload = {
        "model": "qwen3:14b",
        "prompt": prompt,
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        print("Sending to Ollama (no format=json)...")
        r = await client.post("http://localhost:11434/api/generate", json=payload)
        r.raise_for_status()
        data = r.json()
        raw = data.get("response", "")
        print("Raw response:", raw[:1000])

asyncio.run(test_ollama())
