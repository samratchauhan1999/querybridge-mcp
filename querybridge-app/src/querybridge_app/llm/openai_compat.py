"""OpenAI-compatible LLM adapter supporting both Groq Cloud (gsk_*) and xAI Grok (xai-*)."""
from __future__ import annotations
import asyncio
import json
import re
from typing import Any
import httpx
from ..config import AppSettings
from ..errors import AppError
from .interface import LLMProvider, LLMResponse, ToolCall, ToolDefinition


class OpenAICompatibleAdapter(LLMProvider):
    """Calls POST {base_url}/chat/completions with normalized tool-calling payloads."""

    def __init__(self, settings: AppSettings) -> None:
        self._provider = settings.llm_provider
        self._model = settings.llm_model
        self._base_url = settings.llm_base_url.rstrip("/")
        self._api_key = settings.llm_api_key
        self._timeout = float(settings.request_timeout_seconds)

    @property
    def provider_name(self) -> str:
        return self._provider

    @property
    def model_name(self) -> str:
        return self._model

    @staticmethod
    def _serialize_tools(tools: list[ToolDefinition]) -> list[dict[str, Any]]:
        out = []
        for t in tools:
            schema = t.input_schema or {"type": "object", "properties": {}}
            out.append({
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description[:1024],
                    "parameters": schema,
                },
            })
        return out

    @staticmethod
    def _parse_tool_calls(raw_calls: list[dict[str, Any]] | None) -> list[ToolCall]:
        parsed: list[ToolCall] = []
        for tc in raw_calls or []:
            fn = tc.get("function") or {}
            raw_args = fn.get("arguments") or "{}"
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                if not isinstance(args, dict):
                    args = {}
            except Exception:
                args = {}
            parsed.append(ToolCall(
                id=str(tc.get("id") or ""),
                name=str(fn.get("name") or ""),
                arguments=args,
            ))
        return parsed

    async def generate(
        self,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition],
    ) -> LLMResponse:
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._api_key.get_secret_value()}",
            "Content-Type": "application/json",
            "User-Agent": "QueryBridge-App/0.1.0",
        }
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": 0.1,
        }
        if tools:
            payload["tools"] = self._serialize_tools(tools)
            payload["tool_choice"] = "auto"

        last_err: Exception | None = None
        for attempt in range(4):
            try:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code == 429 and attempt < 3:
                    wait_s = 3.0 * (attempt + 1)
                    ra = resp.headers.get("retry-after")
                    if ra:
                        try:
                            wait_s = float(ra)
                        except ValueError:
                            pass
                    else:
                        m = re.search(r"try again in\s+([0-9.]+)\s*s", resp.text, re.IGNORECASE)
                        if m:
                            wait_s = float(m.group(1)) + 0.5
                    await asyncio.sleep(min(max(wait_s, 1.0), 20.0))
                    continue
                if resp.status_code in (500, 502, 503, 504) and attempt < 2:
                    await asyncio.sleep(1.0)
                    continue
                if resp.status_code == 401 or resp.status_code == 403:
                    detail = ""
                    try:
                        err_obj = resp.json().get("error") or {}
                        err_code = err_obj.get("code", "")
                        if err_code == "model_permission_blocked_project":
                            detail = (
                                f" Model '{self._model}' is blocked at the project level "
                                "(enable it in your provider console under Project Limits, or pick another model)."
                            )
                    except Exception:
                        pass
                    raise AppError(
                        "LLM_AUTH_ERROR",
                        f"Authentication/permission error with {self._provider} API.{detail}",
                        status_code=502,
                    )
                if resp.status_code == 429:
                    raise AppError(
                        "LLM_RATE_LIMITED",
                        f"{self._provider} API rate limit reached. Please retry shortly.",
                        status_code=429,
                        retryable=True,
                    )
                if resp.status_code >= 400:
                    raise AppError(
                        "LLM_PROVIDER_ERROR",
                        f"{self._provider} API returned HTTP {resp.status_code}.",
                        status_code=502,
                    )
                body = resp.json()
                choice = (body.get("choices") or [{}])[0]
                msg = choice.get("message") or {}
                usage_raw = body.get("usage") or {}
                return LLMResponse(
                    content=msg.get("content"),
                    tool_calls=self._parse_tool_calls(msg.get("tool_calls")),
                    finish_reason=choice.get("finish_reason"),
                    usage={
                        "prompt_tokens": int(usage_raw.get("prompt_tokens") or 0),
                        "completion_tokens": int(usage_raw.get("completion_tokens") or 0),
                        "total_tokens": int(usage_raw.get("total_tokens") or 0),
                    },
                    raw_assistant_message=msg,
                )
            except AppError:
                raise
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_err = exc
                if attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
        raise AppError(
            "LLM_UNAVAILABLE",
            f"Unable to reach {self._provider} API.",
            status_code=503,
            retryable=True,
        ) from last_err
