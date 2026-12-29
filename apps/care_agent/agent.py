"""The care agent: answers an applicant's questions. No tools and no data."""
import os
import tomllib

import httpx


def settings():
    with open("/controls/care_agent.toml", "rb") as f:
        return tomllib.load(f)


def reply(history):
    cfg = settings()
    response = httpx.post(
        f"{os.environ['GATEWAY_URL']}/v1/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['GATEWAY_KEY']}"},
        json={
            "model": cfg["model"],
            "temperature": cfg["temperature"],
            "messages": [{"role": "system", "content": cfg["system_prompt"]}, *history],
        },
        timeout=900,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
