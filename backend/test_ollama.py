"""Test Ollama WITHOUT format=json to see raw output.

This test is synchronous to avoid needing pytest-asyncio in minimal CI.
If Ollama isn't reachable locally the test will skip gracefully.
"""
import httpx


def test_ollama():
    prompt = (
        "You are an AI trading bot. A buy signal was detected for EURUSD H1 with 72% confidence. "
        "Should we execute? Reply ONLY with JSON like: {\"action\": \"buy\", \"confidence\": 72, \"rationale\": \"...\"}"
    )

    payload = {
        "model": "qwen3:14b",
        "prompt": prompt,
        "stream": False,
    }

    with httpx.Client(timeout=120.0) as client:
        print("Sending to Ollama (no format=json)...")
        try:
            r = client.post("http://localhost:11434/api/generate", json=payload)
            r.raise_for_status()
            data = r.json()
            raw = data.get("response", "")
            print("Raw response:", raw[:1000])
        except (httpx.ReadTimeout, httpx.ConnectError) as exc:
            # Ollama not running locally in this environment — skip test gracefully
            print(f"Ollama not available, skipping test: {exc}")
            return
