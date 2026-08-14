"""Chunking for LLM review.

The natural chunk of code is a *semantic unit* — one function, method, or class —
so most artifacts are reviewed whole. Oversized units are split into overlapping
windows so nothing is silently truncated. For very large files an optional
``llm_chunk`` asks the model itself to propose coherent section boundaries (the
"LLM chunking" path), falling back to deterministic windows when unavailable.
"""

from __future__ import annotations

from . import engine


def windows(text: str, max_chars: int = 48000, overlap: int = 2000) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    out, i = [], 0
    step = max(1, max_chars - overlap)        # never stall when overlap ≥ max_chars
    while i < len(text):
        out.append(text[i:i + max_chars])
        i += step
    return out


def chunks_for(art, *, max_chars: int = 48000) -> list[str]:
    """Review chunks for one artifact (whole when it fits; windowed when not)."""
    parts = windows(art.body, max_chars)
    if len(parts) == 1:
        return parts
    return [f"(part {k+1}/{len(parts)} of {art.qualname})\n{p}"
            for k, p in enumerate(parts)]


_CHUNK_SYS = ("You split a source file into coherent review sections. Return "
              "STRICT JSON {\"sections\": [{\"start\": <line>, \"end\": <line>, "
              "\"label\": \"...\"}]} covering the file with non-overlapping "
              "ranges at natural boundaries (logical groups of definitions). "
              "No prose.")


def llm_chunk(text: str, *, provider: str = "kimi") -> list[tuple[int, int, str]]:
    """Ask the model for logical section boundaries; [] if unavailable."""
    numbered = "\n".join(f"{i+1}: {ln}" for i, ln in enumerate(text.splitlines()))
    d = engine.ask(_CHUNK_SYS, numbered[:14000], provider=provider, max_tokens=1200)
    out = []
    for s in (d or {}).get("sections", []):
        try:
            out.append((int(s["start"]), int(s["end"]), s.get("label", "")))
        except (KeyError, ValueError, TypeError):
            continue
    return out
