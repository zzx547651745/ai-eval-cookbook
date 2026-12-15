"""Lightweight OpenAI-Compatible LLM client with zero-cost Mock replay mode.

Upgrades:
- Automatically loads `.env` from cwd or repository root (via python-dotenv when
  installed, with a zero-dependency fallback parser).
- Strictly separates mock-only metadata (`mock_context`, legacy `case_meta`) from
  OpenAI SDK request parameters so live mode never raises unexpected-kwarg errors.
- Records actual `sent_params` on `LLMResponse` for transparent benchmark logging.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# Whitelist of OpenAI chat.completions.create parameters forwarded in live mode.
OPENAI_CHAT_ALLOWED_KWARGS = frozenset(
    {
        "max_tokens",
        "max_completion_tokens",
        "top_p",
        "seed",
        "stop",
        "presence_penalty",
        "frequency_penalty",
        "response_format",
        "tools",
        "tool_choice",
        "parallel_tool_calls",
        "n",
        "timeout",
        "extra_headers",
        "extra_body",
        "user",
    }
)

_ENV_LOADED = False


def load_repo_dotenv(dotenv_path: Path | None = None, override: bool = False) -> Path | None:
    """Load `.env` from the provided path, cwd, or repo root without requiring python-dotenv."""
    candidates: list[Path] = []
    if dotenv_path is not None:
        candidates.append(dotenv_path)
    else:
        candidates.append(Path.cwd() / ".env")
        candidates.append(Path(__file__).resolve().parent.parent / ".env")

    target = next((p for p in candidates if p.is_file()), None)
    if target is None:
        return None

    try:
        from dotenv import load_dotenv  # type: ignore[import-untyped]

        load_dotenv(target, override=override)
        return target
    except ImportError:
        pass

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and (override or key not in os.environ):
            os.environ[key] = val
    return target


def _ensure_env_loaded() -> None:
    global _ENV_LOADED
    if not _ENV_LOADED:
        load_repo_dotenv()
        _ENV_LOADED = True


@dataclass
class LLMResponse:
    content: str
    model: str
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    mode: str = "mock"
    sent_params: dict[str, Any] = field(default_factory=dict)
    usage_source: str = "estimated"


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
        _ensure_env_loaded()
        self.mode = (mode or os.getenv("EVAL_MODE", "mock")).lower()
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.model = model or os.getenv("LLM_MODEL", "mock-model-v1")
        self.mock_handler = mock_handler
        self._client = None

        if self.mode == "live":
            if not self.api_key:
                raise ValueError(
                    "LLM_API_KEY is required when EVAL_MODE=live. "
                    "Set it in your environment or in a `.env` file at the repository root."
                )
            from openai import OpenAI  # Lazy import so mock mode needs zero third-party deps

            self._client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.0,
        *,
        mock_context: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        # Separate mock-only metadata from real OpenAI SDK kwargs.
        legacy_meta = kwargs.pop("case_meta", None)
        sdk_kwargs = {k: v for k, v in kwargs.items() if k in OPENAI_CHAT_ALLOWED_KWARGS and v is not None}
        mock_kwargs = dict(kwargs)
        if mock_context is not None:
            mock_kwargs["mock_context"] = mock_context
        if legacy_meta is not None:
            mock_kwargs["case_meta"] = legacy_meta

        sent_params: dict[str, Any] = {
            "model": self.model,
            "temperature": temperature,
            **sdk_kwargs,
        }

        start = time.perf_counter()
        if self.mode == "mock":
            if self.mock_handler is not None:
                text = self.mock_handler(messages, mock_kwargs)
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
                sent_params=sent_params,
                usage_source="estimated_char_div4",
            )

        assert self._client is not None
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            **sdk_kwargs,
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
            sent_params=sent_params,
            usage_source="provider_usage" if usage else "unavailable",
        )
