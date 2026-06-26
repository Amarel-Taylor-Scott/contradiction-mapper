"""Extract the artifacts to review — every function, method, class, and file.

Each artifact carries exactly what a contradiction review needs: its name and
qualified name, signature, **docstring** (the stated intent), its **source body**
(which includes inline comments — the implementation reality), and a stable
location. The reviewer's whole job is to find where the stated intent and the
implementation reality disagree, so we keep both side by side.
"""

from __future__ import annotations

import ast
import hashlib
import os
from dataclasses import dataclass, field

CODE_EXT = {".py"}


@dataclass
class Artifact:
    kind: str                       # function | method | class | module
    name: str
    qualname: str
    path: str
    line: int
    end_line: int
    signature: str = ""
    docstring: str = ""
    body: str = ""                  # raw source span (comments included)
    calls: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = hashlib.sha1(
                f"{self.path}:{self.qualname}:{self.line}".encode()).hexdigest()[:12]

    @property
    def loc(self) -> str:
        return f"{os.path.basename(self.path)}:{self.line}"

    @property
    def has_doc(self) -> bool:
        return bool(self.docstring.strip())


def _sig(node) -> str:
    try:
        args = ast.unparse(node.args)
    except Exception:  # noqa: BLE001
        args = ", ".join(a.arg for a in node.args.args)
    return f"{node.name}({args})"


def extract_file(path: str) -> list[Artifact]:
    try:
        src = open(path, encoding="utf-8", errors="replace").read()
        tree = ast.parse(src)
    except (OSError, SyntaxError, ValueError):
        return []
    lines = src.splitlines()

    def span(node) -> str:
        a = node.lineno - 1
        b = getattr(node, "end_lineno", node.lineno)
        return "\n".join(lines[a:b])

    arts: list[Artifact] = []
    moddoc = ast.get_docstring(tree) or ""
    out_names, out_funcs = [], []

    def walk(node, qual: str, cls: str | None):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "method" if cls else "function"
                qn = f"{qual}.{ch.name}" if qual else ch.name
                calls = sorted({getattr(c.func, "id", None) or getattr(c.func, "attr", None)
                                for c in ast.walk(ch) if isinstance(c, ast.Call)} - {None})
                arts.append(Artifact(
                    kind, ch.name, qn, path, ch.lineno,
                    getattr(ch, "end_lineno", ch.lineno), _sig(ch),
                    ast.get_docstring(ch) or "", span(ch), calls,
                    {"class": cls, "decorators": [ast.unparse(d) for d in ch.decorator_list]}))
                out_names.append(ch.name)
                walk(ch, qn, cls)
            elif isinstance(ch, ast.ClassDef):
                qn = f"{qual}.{ch.name}" if qual else ch.name
                arts.append(Artifact(
                    "class", ch.name, qn, path, ch.lineno,
                    getattr(ch, "end_lineno", ch.lineno),
                    f"class {ch.name}", ast.get_docstring(ch) or "",
                    span(ch)[:2000], [], {"bases": [ast.unparse(b) for b in ch.bases]}))
                walk(ch, qn, ch.name)
            else:
                walk(ch, qual, cls)

    walk(tree, "", None)
    # a module-level artifact (its docstring vs. the file's actual contents)
    outline = ", ".join(a.qualname for a in arts if a.kind in ("function", "class"))[:600]
    arts.insert(0, Artifact(
        "module", os.path.basename(path), os.path.basename(path), path, 1,
        len(lines), "", moddoc,
        f'"""{moddoc[:400]}"""\n# defines: {outline}', [], {"loc": len(lines)}))
    return arts


def extract(target: str, *, max_files: int = 300) -> list[Artifact]:
    if os.path.isfile(target):
        return extract_file(target)
    out, n = [], 0
    for dp, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if not d.startswith(".")
                   and d not in ("node_modules", "__pycache__", "dist", "build", "venv", ".venv")]
        for fn in sorted(files):
            if os.path.splitext(fn)[1].lower() in CODE_EXT:
                out += extract_file(os.path.join(dp, fn))
                n += 1
                if n >= max_files:
                    return out
    return out
