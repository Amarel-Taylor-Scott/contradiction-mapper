"""LLM engine binding — reuses the workspace provider seam (Kimi / GLM via
Ollama Cloud). One ``ask`` returning parsed JSON; degrades to ``None`` when no
engine is reachable so the harness can run its deterministic parts offline."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys

_p = None


def _locate() -> str | None:
    env = os.environ.get("CONTRAMAP_ENGINE_DIR")
    if env and os.path.exists(os.path.join(env, "providers.py")):
        return env
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for root in (here, os.path.dirname(here), os.path.dirname(os.path.dirname(here))):
        cand = os.path.join(root, "dev_loop")
        if os.path.exists(os.path.join(cand, "providers.py")):
            return cand
    d = os.path.expanduser("~/code_projects/dev_loop")
    return d if os.path.exists(os.path.join(d, "providers.py")) else None


def providers():
    global _p
    if _p is None:
        d = _locate()
        if not d:
            raise RuntimeError("dev_loop/providers.py not found (set CONTRAMAP_ENGINE_DIR)")
        spec = importlib.util.spec_from_file_location(
            "contramap_providers", os.path.join(d, "providers.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = m
        spec.loader.exec_module(m)  # type: ignore
        _p = m
    return _p


def available(provider: str = "kimi") -> bool:
    try:
        return bool(providers().available().get(provider))
    except Exception:  # noqa: BLE001
        return False


# Floor every request up to the model's full output budget — these are reasoning
# models that need the headroom; the cap is never the binding constraint.
MAX_TOKENS = int(__import__("os").environ.get("LLM_MAX_TOKENS", "131072"))


def ask(system: str, prompt: str, *, provider: str = "kimi",
        model: str | None = None, max_tokens: int = 0):
    try:
        res = providers().complete(
            provider, [{"role": "system", "content": system},
                       {"role": "user", "content": prompt}],
            model=model, max_tokens=max(int(max_tokens or 0), MAX_TOKENS),
            temperature=0.0)
        txt = res["message"].get("content") or res["message"].get("reasoning") or ""
    except Exception:  # noqa: BLE001
        return None
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
