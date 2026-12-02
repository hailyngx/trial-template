"""The ONLY place the Anthropic SDK is called. Every call is logged: tokens, cache, $, latency.

    llm = LLM()                       # credentials from env (ANTHROPIC_API_KEY or an `ant` login)
    resp = llm.create(timeout=60, model=MODEL, max_tokens=..., messages=[...])
    llm.usage()                       # -> {"llm_calls", "cost_usd", tokens..., "llm_latency_s"}

Config comes from env so model/effort swaps never need a code change:
    TRIAL_MODEL (default claude-opus-5-5), TRIAL_EFFORT (default medium)
"""
from __future__ import annotations

import os
import time

MODEL = os.environ.get("TRIAL_MODEL", "claude-opus-5-5")
EFFORT = os.environ.get("TRIAL_EFFORT", "medium")

# USD per million tokens. List prices cached 2026-11; re-check before quoting $ on a slide.
# cache_write is an ASSUMPTION (1.25x input, 5-minute TTL); verify against the Console after the smoke run.
PRICES = {
    "claude-opus-5-5":   {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_read": 0.10, "cache_write": 2.50},
    "claude-haiku-5-5":  {"input": 0.10, "output": 0.50, "cache_read": 0.01, "cache_write": 0.125},
    "claude-fable-5-2":  {"input": 8.00, "output": 40.00, "cache_read": 0.20, "cache_write": 10.00},
}


def _n(usage, name: str) -> int:
    return getattr(usage, name, 0) or 0


class LLM:
    def __init__(self, client=None) -> None:
        if client is None:
            import anthropic  # imported lazily so tests and the harness run without the SDK
            client = anthropic.Anthropic()
        self.client = client
        self.calls: list = []

    def create(self, timeout=None, **kwargs):
        """messages.create with a per-call timeout (1 retry) and a usage/cost log entry."""
        t0 = time.time()
        if timeout is not None and hasattr(self.client, "with_options"):
            resp = self.client.with_options(timeout=timeout, max_retries=1).messages.create(**kwargs)
        else:  # test fakes have no with_options
            resp = self.client.messages.create(**kwargs)
        u = getattr(resp, "usage", None)
        e = {
            "model": kwargs.get("model"),
            "input_tokens": _n(u, "input_tokens"),
            "output_tokens": _n(u, "output_tokens"),
            "cache_creation_input_tokens": _n(u, "cache_creation_input_tokens"),
            "cache_read_input_tokens": _n(u, "cache_read_input_tokens"),
            "latency_s": round(time.time() - t0, 3),
            "stop_reason": getattr(resp, "stop_reason", None),
        }
        e["cost_usd"] = self.cost(e)
        self.calls.append(e)
        return resp

    @staticmethod
    def cost(e: dict) -> float:
        p = PRICES.get(e["model"])
        if p is None:
            return 0.0  # unknown model: add it to PRICES, or $ will read as 0
        return (e["input_tokens"] * p["input"] + e["output_tokens"] * p["output"]
                + e["cache_read_input_tokens"] * p["cache_read"]
                + e["cache_creation_input_tokens"] * p["cache_write"]) / 1_000_000

    def usage(self) -> dict:
        s = lambda k: sum(c[k] for c in self.calls)  # noqa: E731
        return {
            "llm_calls": len(self.calls),
            "cost_usd": round(s("cost_usd"), 6),
            "input_tokens": s("input_tokens"),
            "output_tokens": s("output_tokens"),
            "cache_read_input_tokens": s("cache_read_input_tokens"),
            "cache_creation_input_tokens": s("cache_creation_input_tokens"),
            "llm_latency_s": round(s("latency_s"), 3),
        }


def text_of(resp) -> str:
    """Concatenate the text blocks of a response (skips thinking/tool blocks)."""
    return "".join(getattr(b, "text", "") for b in getattr(resp, "content", []) if getattr(b, "type", "") == "text").strip()


def structured(llm: "LLM", *, system: str, user, schema: dict, model: str = MODEL, effort: str = EFFORT,
               max_tokens: int = 16000, timeout: float = 120, cache: bool = True) -> dict:
    """One call that returns JSON matching `schema` (structured outputs via output_config.format).

    schema: a JSON Schema object with "additionalProperties": false and "required" on every object.
    Returns the parsed dict. Raises ValueError on refusal / max_tokens / unparsable output, so the
    caller can record a note and keep the spend visible.
    """
    import json
    params = dict(model=model, max_tokens=max_tokens, system=system,
                  messages=[{"role": "user", "content": user}],
                  output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}})
    if cache:
        params["cache_control"] = {"type": "ephemeral"}
    resp = llm.create(timeout=timeout, **params)
    if resp.stop_reason in ("refusal", "max_tokens"):
        raise ValueError(f"stop_reason={resp.stop_reason}")
    try:
        return json.loads(text_of(resp))
    except json.JSONDecodeError as e:
        raise ValueError(f"unparsable JSON: {e}") from e
