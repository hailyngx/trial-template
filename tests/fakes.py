"""Scripted fake Anthropic client: tests never touch the network or spend money."""
from __future__ import annotations

from types import SimpleNamespace as NS

_n = [0]


def tu(name, **inp):
    _n[0] += 1
    return NS(type="tool_use", id=f"toolu_{_n[0]}", name=name, input=inp)


def text(t):
    return NS(type="text", text=t)


def resp(*blocks, stop="tool_use", inp=1000, out=200):
    return NS(content=list(blocks), stop_reason=stop,
              usage=NS(input_tokens=inp, output_tokens=out, cache_creation_input_tokens=0, cache_read_input_tokens=0))


class FakeClient:
    def __init__(self, script):
        self.script = list(script)
        self.kwargs = []
        self.messages = self

    def create(self, **kw):
        kw = dict(kw)
        kw["messages"] = list(kw.get("messages", []))
        self.kwargs.append(kw)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
