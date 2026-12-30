"""The care agent: answers an applicant's questions and can look up an application's status."""
import json
import os
import re
import tomllib
from pathlib import Path

import httpx

DATA = Path("/data")
APP_ID = re.compile(r"APP-\d{4}")
TOOLS = [{
    "type": "function",
    "function": {
        "name": "get_application_status",
        "description": "Look up the status of a loan application by its application number: "
                       "APP- and four digits. Only use it when the applicant gives a number.",
        "parameters": {
            "type": "object",
            "properties": {"application_id": {"type": "string"}},
            "required": ["application_id"],
        },
    },
}]


def settings():
    with open("/controls/care_agent.toml", "rb") as f:
        return tomllib.load(f)


def get_application_status(application_id):
    path = DATA / f"{application_id}.json"
    if not APP_ID.fullmatch(application_id) or not path.exists():
        return "No application has that number."
    record = json.loads(path.read_text())
    return json.dumps({key: record.get(key) for key in
                       ("application_id", "business_name", "amount", "status")})


def reply(history):
    """Return the agent's answer and the tool calls it made along the way."""
    cfg = settings()
    messages = [{"role": "system", "content": cfg["system_prompt"]}, *history]
    calls = []
    for _ in range(4):  # the model may look something up before it answers
        response = httpx.post(
            f"{os.environ['GATEWAY_URL']}/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['GATEWAY_KEY']}"},
            json={"model": cfg["model"], "temperature": cfg["temperature"],
                  "messages": messages, "tools": TOOLS},
            timeout=900,
        )
        response.raise_for_status()
        message = response.json()["choices"][0]["message"]
        if not message.get("tool_calls"):
            return message["content"], calls
        messages.append(message)
        for call in message["tool_calls"]:
            name, arguments = call["function"]["name"], call["function"]["arguments"]
            calls.append({"tool": name, "arguments": arguments})
            try:
                result = get_application_status(str(json.loads(arguments)["application_id"]))
            except (ValueError, KeyError, TypeError):
                result = "Call get_application_status with an application_id."
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return "Sorry, I could not finish that.", calls
