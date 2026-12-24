# contradiction-mapper

> A codegraph harness that uses LLMs to review **every function, method, and
> file** for **contradictions** - where the stated intent (name, docstring,
> comments) disagrees with what the code actually does, and where two parts of a
> codebase conflict with each other. Chunked for the LLM, ranked by severity, and
> every finding **confirmed by a second, skeptical model** to keep precision high.

```
extract artifacts ─▶ internal review ─▶ cross-check ─▶ second-model verify ─▶ rank
 (AST: name/sig/      (each artifact vs    (candidate pairs   (a DIFFERENT model     (severity ×
  docstring/body)      ITSELF)              that may disagree)  confirms or rejects)   confidence)
```

## What it catches

- **Intent vs. implementation** - *"docstring says even, code tests odd"*,
  *"says ascending, sorts descending"*, *"promises never raises, divides
  unguarded"*, a name that lies, a default documented one way and set another.
- **Cross-codebase conflicts** - the same operation implemented inconsistently in
  two places, conflicting assumptions/invariants, a docstring that contradicts
  another function's behavior, duplicated logic that has drifted.

Real output (from the seeded demo, every finding second-model **✓verified**):

```
🔴 [internal] Docstring says add tax, code subtracts it   (score 1.0, conf 0.99 ✓verified)
   sample_buggy.py:23
   The docstring states 'Add 8.25% sales tax…' but the code returns
   price - price * 0.0825, which subtracts the tax. → Fix: return price * 1.0825
```

## How it stays honest

Contradiction detection is **false-positive-prone**, so precision is the whole
game:

1. **Both sides, always** - the reviewer is shown the stated intent *and* the
   implementation and must cite both; vague claims are rejected.
2. **Chunking** - each function/class is reviewed as a whole semantic unit;
   oversized bodies are split into overlapping windows (or, optionally, the model
   proposes section boundaries) so nothing is silently truncated.
3. **Second-model verification** - a *different* model (never the one that raised
   the finding) re-checks each claim skeptically and defaults to "not a
   contradiction" when unsure. Verified findings are boosted; rejected ones sink.
4. **Bounded + parallel** - a per-artifact limit and a candidate-pair cap keep
   cost predictable; cross-pairs come from an inverted index, never O(n²).

## Use it

```bash
python3 -m contramap audit ./src --provider kimi -o findings.jsonl --report
python3 -m contramap audit one_file.py                 # quick single-file audit
python3 -m contramap audit ./src --no-verify --cross 30   # faster / wider
python3 -m contramap report findings.jsonl             # re-render a saved run
```

```python
from contramap import audit, report
arts, findings, run = audit("path/to/code", provider="kimi")
print(report(findings))
for f in findings:
    print(f.severity, f.score, f.title, f.locations, "verified=" + str(f.verified))
```

## Layout

```
contramap/
  artifacts.py   AST → functions/methods/classes/modules (name, signature, docstring, body)
  chunk.py       semantic chunking + overlapping windows + optional LLM boundaries
  review.py      internal contradictions (intent vs implementation)
  crosscheck.py  candidate pairs (same-name / lexical) → cross-artifact conflicts
  verify.py      skeptical second-model confirmation (precision)
  findings.py    Finding model · severity×confidence ranking · markdown + JSONL
  pipeline.py    extract → review → cross-check → verify → rank
  engine.py      LLM via the workspace provider seam (Kimi/GLM)
  cli.py         audit / report
```

## Notes

Python today (the artifact extractor is the only language-specific part - add a
tree-sitter/`codemap` bridge for more). The LLM layer reuses this workspace's
provider seam (`CONTRAMAP_ENGINE_DIR` / `--provider` to point elsewhere) and the
deterministic extraction runs offline with `--no-llm`. Pairs naturally with
[`hybrid-graph-mapper`](https://github.com/Amarel-Taylor-Scott/hybrid-graph-mapper)
(build the graph) - this one audits it. MIT.

See [ATTRIBUTION_AND_PRIOR_ART.md](ATTRIBUTION_AND_PRIOR_ART.md) for foundational comment-code inconsistency, cross-examination verification, and static-analysis references.

## Multi-Silo Analog 0-100 Org Brain Pipeline & Ecosystem

`contradiction-mapper` drives **Epistemic Contention & Divergence** measurement across **CodeGraph** and **DocGraph** artifacts in the **CodeGraph + DocGraph + Interrogatory -> `org-brain-generator` `v0.8.0` Multi-Silo Org Brain pipeline**, mapping severity-weighted and second-model corroborated findings onto continuous `0-100%` (`0-100`) Analog Confidence, Signal Strength, and Contention scales with **`70%` (`70/100`) Default Usable Confidence** (retaining sub-`70%` uncorroborated candidates in the analog manifold with their exact `0-100` score).

- [org-brain-generator](https://github.com/Amarel-Taylor-Scott/org-brain-generator) - MIT pure-stdlib `v0.8.0` Multi-Silo Analog `0-100` Epistemic Org Brain generator (`37+` CLI subcommands, Obsidian vault sync, STDIO + HTTP `/mcp/v1` MCP server).
- [Interactive Playgrounds](https://amarel-taylor-scott.github.io/playgrounds/) - Browser-based continuous `0-100%` Analog Confidence, Signal Strength, and Contention playgrounds.
- [0-100 Analog Confidence & Contention Grader](https://teleionlabs.com/grader) - Calibrate organizational context signals across continuous `0-100` epistemic levels (`70%` Default Usable Confidence).
- [Teleion Labs](https://teleionlabs.com/): Your Org Brain is a combined graph and vector database that supercharges your bots and agents. [One price.](https://teleionlabs.com/pricing) $49 a month. Customer support. 30-day refund, no questions asked. That's it.
