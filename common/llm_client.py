"""Lightweight OpenAI-Compatible LLM client with zero-cost Mock replay mode."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class LLMResponse:
    content: str
    model: str
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    mode: str = "mock"


class EvalLLMClient:
    """Dual-mode client supporting offline mock replay and any OpenAI-Compatible API."""

    def __init__(
        self,
        mode: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        mock_handler: Callable[[list[dict[str, str]], dict[str, Any]], str] | None = None,
    ) -> None:
        self.mode = (mode or os.getenv("EVAL_MODE", "mock")).lower()
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL", "mock-model-v1")
        self.mock_handler = mock_handler
        self._client = None

        if self.mode == "live":
            if not self.api_key:
                raise ValueError("LLM_API_KEY is required when EVAL_MODE=live.")
            from openai import OpenAI  # Lazy import so mock mode needs zero third-party deps

            self._client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        **kwargs: Any,
    ) -> LLMResponse:
        start = time.perf_counter()
        if self.mode == "mock":
            if self.mock_handler is not None:
                text = self.mock_handler(messages, kwargs)
            else:
                last_user = next(
                    (m["content"] for m in reversed(messages) if m.get("role") == "user"),
                    "",
                )
                text = f"[MOCK RESPONSE] Echo summary for: {last_user[:80]}"
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            in_tok = sum(len(m.get("content", "")) for m in messages) // 4
            out_tok = max(1, len(text) // 4)
            return LLMResponse(
                content=text,
                model=self.model,
                latency_ms=round(elapsed_ms, 2),
                input_tokens=in_tok,
                output_tokens=out_tok,
                mode="mock",
            )

        assert self._client is not None
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            **kwargs,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        usage = resp.usage
        return LLMResponse(
            content=resp.choices[0].message.content or "",
            model=resp.model or self.model,
            latency_ms=round(elapsed_ms, 2),
            input_tokens=getattr(usage, "prompt_tokens", 0) if usage else 0,
            output_tokens=getattr(usage, "completion_tokens", 0) if usage else 0,
            mode="live",
        )
