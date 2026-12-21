---
name: contradiction-mapper
description: Pure-stdlib-core CodeGraph and DocGraph contention harness extracting AST intent/implementation units, lexical cross-artifact candidate pairs, and multi-model corroborated divergence scores.
---

# contradiction-mapper

Detect internal intent-versus-implementation discrepancies (names, docstrings, comments vs. AST bodies) and cross-artifact behavioral conflicts across codebases using deterministic AST extraction, overlapping semantic windowing, inverted-index candidate pairing, and skeptical second-model corroboration.

## CLI & Python Quickstart

```bash
# Deterministic offline extraction + candidate pairing (no external model calls)
python3 -m contramap audit ./src --no-llm -o /tmp/findings.jsonl --report

# Re-render saved findings report
python3 -m contramap report /tmp/findings.jsonl
```

```python
from contramap import artifacts, chunk, crosscheck

arts = artifacts.extract_file("service.py")
pairs = crosscheck.candidates(arts, k=15)
```

## CodeGraph + DocGraph + Interrogatory -> org-brain-generator v0.8.0 Multi-Silo Pipeline

- `contradiction-mapper` computes cross-artifact **Epistemic Contention** across **CodeGraph** implementations and **DocGraph** specifications feeding `org-brain-generator` `v0.8.0` Multi-Silo Org Brain workspaces alongside `interrogation-compiler`.
- Finding confidence and severity-weighted `Finding.score` (`0.0-1.0`) calibrate directly onto continuous `0-100%` (`0-100`) Analog Confidence, Signal Strength, and Contention scales (`round(100.0 * finding.score, 1)`), avoiding rigid binary verdicts.
- Multi-Silo Org Brain retrieval and conflict triage apply **`70%` (`70/100`) Default Usable Confidence** (`default_usable_confidence_0_100 = 70`): second-model corroborated contentions above `70%` surface as high-confidence divergence signals while sub-`70%` candidate tensions remain retained in the analog manifold with their exact `0-100` score.

## Guardrails

- Keep core AST extraction, chunk windowing, inverted-index candidate pairing, and finding serialization strictly pure Python standard library.
- Route optional model verification strictly through cloud or frontier inference providers; never depend on local Ollama daemons.
