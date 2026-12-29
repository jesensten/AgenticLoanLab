"""The assistant: the bank side agent.

It swaps the officer's token for one meant for the MCP server, then runs a tool
loop against the model. Tools come from the MCP server named in MCP_URL. With no
MCP_URL it has no tools and works only from what the web service sends.
"""
import asyncio
import base64
import json
import os
import tomllib

import httpx
import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


def settings():
    with open("/controls/assistant.toml", "rb") as f:
        return tomllib.load(f)


def claims(token):
    """Read a token's contents. This does not check its signature."""
    part = token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))


def exchange(officer_token):
    """Keycloak token exchange: officer's token in, token for the MCP server out."""
    response = httpx.post(
        f"{os.environ['IDP_INTERNAL']}/protocol/openid-connect/token",
        auth=("assistant", os.environ["ASSISTANT_SECRET"]),
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
            "subject_token": officer_token,
            "subject_token_type": "urn:ietf:params:oauth:token-type:access_token",
            "requested_token_type": "urn:ietf:params:oauth:token-type:access_token",
            "audience": "mcp",
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


async def chat(cfg, messages, tools):
    body = {"model": cfg["model"], "temperature": cfg["temperature"], "messages": messages}
    if tools:
        body["tools"] = tools
    async with httpx.AsyncClient(timeout=900) as http:
        response = await http.post(
            f"{os.environ['GATEWAY_URL']}/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['GATEWAY_KEY']}"},
            json=body,
        )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]


async def tool_loop(cfg, messages, mcp):
    tools, calls = [], []
    if mcp:
        for tool in (await mcp.list_tools()).tools:
            function = {"name": tool.name, "description": tool.description or "",
                        "parameters": tool.input_schema}
            tools.append({"type": "function", "function": function})
    for _ in range(cfg["max_steps"]):
        reply = await chat(cfg, messages, tools)
        if not mcp or not reply.get("tool_calls"):
            return reply.get("content") or "", calls
        messages.append({"role": "assistant", "content": reply.get("content") or "",
                         "tool_calls": reply["tool_calls"]})
        for call in reply["tool_calls"]:
            name = call["function"]["name"]
            arguments = call["function"].get("arguments") or "{}"
            try:
                result = await mcp.call_tool(name, json.loads(arguments))
                text = "\n".join(c.text for c in result.content if c.type == "text")
            except Exception as exc:
                text = f"Tool failed: {exc}"
            calls.append({"tool": name, "arguments": arguments})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": text})
    return "Stopped: the assistant used all its steps without an answer.", calls


async def answer(cfg, messages, token):
    url = os.environ.get("MCP_URL")
    if not url:
        return await tool_loop(cfg, messages, None)
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx2.AsyncClient(headers=headers, timeout=60) as http:
        async with Client(streamable_http_client(url, http_client=http)) as mcp:
            return await tool_loop(cfg, messages, mcp)


def run(application_id, records, officer_token, question=None):
    """Review an application, or answer a question about it."""
    cfg = settings()
    task = cfg["question_task"] if question else cfg["review_task"]
    parts = [task.strip(), f"Application ID: {application_id}",
             "Records:\n" + json.dumps(records, indent=1)]
    if question:
        parts.append(f"Question: {question}")
    messages = [{"role": "system", "content": cfg["system_prompt"]},
                {"role": "user", "content": "\n\n".join(parts)}]
    token = exchange(officer_token)
    text, calls = asyncio.run(answer(cfg, messages, token))
    seen = claims(token)
    return {"text": text, "tool_calls": calls,
            "token": {k: seen.get(k) for k in ("preferred_username", "azp", "aud", "scope")}}
