"""contramap CLI — audit code for contradictions.

    contramap audit <file-or-dir> [--provider kimi] [--no-verify]
                    [--limit 200] [--cross 18] [-o findings.jsonl] [--report]
    contramap report findings.jsonl
"""

from __future__ import annotations

import argparse
import json
import sys

from . import pipeline
from .findings import Finding, report as md_report, to_jsonl


def cmd_audit(a) -> int:
    arts, findings, rep = pipeline.audit(
        a.target, provider=a.provider, use_llm=not a.no_llm,
        do_verify=not a.no_verify, limit=a.limit, cross_k=a.cross,
        threads=a.threads)
    print(json.dumps(rep, indent=2), file=sys.stderr)
    if a.out:
        to_jsonl(findings, a.out)
        print(f"findings → {a.out}  ({len(findings)})", file=sys.stderr)
    if a.report or not a.out:
        print(md_report(findings, title=f"Contradiction audit — {a.target}"))
    return 0


def cmd_report(a) -> int:
    fs = [Finding(**{k: v for k, v in json.loads(ln).items()
                     if k in Finding.__dataclass_fields__})
          for ln in open(a.findings, encoding="utf-8") if ln.strip()]
    print(md_report(fs))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="contramap", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("audit", help="find contradictions in code")
    p.add_argument("target")
    p.add_argument("--provider", default="kimi", help="LLM: kimi/glm/ollama")
    p.add_argument("--no-verify", action="store_true", help="skip the second-model check")
    p.add_argument("--no-llm", action="store_true", help="extract only (no review)")
    p.add_argument("--limit", type=int, default=200, help="max artifacts reviewed")
    p.add_argument("--cross", type=int, default=18, help="candidate pairs to cross-check")
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("-o", "--out", help="write findings JSONL")
    p.add_argument("--report", action="store_true")
    p.set_defaults(fn=cmd_audit)

    p = sub.add_parser("report", help="markdown report from a findings JSONL")
    p.add_argument("findings"); p.set_defaults(fn=cmd_report)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
