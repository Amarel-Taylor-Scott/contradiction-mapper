# Attribution and Prior Art

`contradiction-mapper` (`contramap`) is a clean-room, zero-dependency Python standard-library core implementation released under the [MIT License](LICENSE). No third-party source code is copied or vendored.

## Foundational Concepts and Literature

1. **Comment-Code and Specification-Implementation Inconsistency Detection:**
   - Lin Tan, Ding Yuan, Gopal Krishna, and Yuanyuan Zhou, *"/* iComment: Bugs or Bad Comments? */"*, *Proceedings of the 21st ACM SIGOPS Symposium on Operating Systems Principles (SOSP '07)*, 145-158 (2007).
   - Bertrand Meyer, *"Applying 'Design by Contract'"*, *IEEE Computer*, 25(10), 40-51 (1992).
2. **Cross-Examination and Skeptical Multi-Model Verification:**
   Geoffrey Irving, Paul Christiano, and Dario Amodei, *"AI safety via debate"*, *arXiv:1805.00899* (2018), motivating independent second-verifier scrutiny to suppress single-evaluator false positives and calibrate continuous confidence levels.
3. **Inverted-Index Candidate Blocking:**
   Lexical and identifier-based blocking avoids quadratic `O(n^2)` pairwise comparison across large artifact sets while surfacing high-overlap sibling definitions.

## Clean-Room Implementation Scope

All AST artifact extractors (`contramap/artifacts.py`), overlapping window chunkers (`contramap/chunk.py`), inverted-index candidate pairers (`contramap/crosscheck.py`), review and corroboration stages (`contramap/review.py`, `contramap/verify.py`), continuous scoring and JSONL/Markdown reporters (`contramap/findings.py`, `contramap/pipeline.py`), CLI entry points (`contramap/cli.py`), and unit tests (`tests/`) were authored from scratch in pure Python standard library.
