#!/usr/bin/env python3
"""Run the cross-language missing-value spec (spec.json).

For every (case, language) entry the runner executes the code snippet where a
runtime is available (Python, SQLite via the stdlib, C++ via g++), normalizes the
outcome to a shared token, and compares it with the expected token.

Entries for languages it cannot run here (R, Julia) are reported as DOCUMENTED:
their expected values are unverified until a runner for that language exists.

Usage:  python run_spec.py        # prints results, writes matrix.md, exit 1 on any FAIL
"""
from __future__ import annotations

import json
import math
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
LANG_ORDER = ["python", "python+numpy", "python+pandas", "python+pandas[nullable]",
              "sql", "cpp", "r", "julia"]

CPP_TEMPLATE = r"""#include <bits/stdc++.h>
template <class T> std::string show(T v) {
  if constexpr (std::is_same_v<T, bool>) return v ? "true" : "false";
  else if constexpr (std::is_floating_point_v<T>) {
    if (std::isnan(v)) return "nan";
    char b[64]; std::snprintf(b, sizeof b, "%.17g", (double)v); return b;
  } else return std::to_string(v);
}
int main() { std::cout << show(@@EXPR@@) << std::endl; }
"""


def norm(v) -> str:
    """Map a Python value onto the shared result tokens."""
    if hasattr(v, "item"):          # numpy scalars
        v = v.item()
    if v is None or type(v).__name__ == "NAType":
        return "missing"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and math.isnan(v):
        return "nan"
    return str(v)


def run_python(code: str) -> str:
    import numpy as np
    import pandas as pd
    env = {"np": np, "pd": pd, "nan": float("nan"), "statistics": statistics}
    try:
        return norm(eval(code, env))
    except Exception:
        return "error"


def run_sql(code: str, kind: str) -> str:
    try:
        v = sqlite3.connect(":memory:").execute(code).fetchone()[0]
    except Exception:
        return "error"
    if kind == "bool" and v in (0, 1):   # SQLite has no boolean type
        return "true" if v else "false"
    return norm(v)


def run_cpp(code: str) -> str:
    with tempfile.TemporaryDirectory() as d:
        src, exe = Path(d) / "t.cpp", Path(d) / "t"
        src.write_text(CPP_TEMPLATE.replace("@@EXPR@@", code))
        c = subprocess.run(["g++", "-std=c++17", "-O0", "-w", "-o", str(exe), str(src)],
                           capture_output=True, text=True)
        if c.returncode:
            first = (c.stderr.strip().splitlines() or ["?"])[0]
            return f"compile-error: {first[:60]}"
        r = subprocess.run([str(exe)], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else "error"


def same(expected: str, actual: str) -> bool:
    if expected == actual:
        return True
    try:
        return math.isclose(float(expected), float(actual))
    except ValueError:
        return False


def execute(lang: str, entry: dict, kind: str):
    """Return the actual token, or None when this language cannot be run here."""
    base = lang.split("+")[0]
    if base == "python":
        return run_python(entry["code"])
    if base == "sql":
        return run_sql(entry["code"], kind)
    if base == "cpp":
        if shutil.which("g++") is None:
            return "SKIPPED"   # no C++ compiler installed: skip instead of crashing
        return run_cpp(entry["code"])
    return None


def main() -> int:
    spec = json.loads((HERE / "spec.json").read_text())
    counts = {"PASS": 0, "FAIL": 0, "SKIPPED": 0, "DOCUMENTED": 0, "N/A": 0}
    cells: dict[tuple[str, str], str] = {}

    print(f"{'case':32} {'language':24} {'expected':22} {'actual':22} status")
    print("-" * 110)
    for case in spec["cases"]:
        for lang, entry in case["results"].items():
            exp = entry["expected"]
            if exp == "n/a":
                status, act = "N/A", "-"
            else:
                act = execute(lang, entry, case["kind"])
                if act is None:
                    status, act = "DOCUMENTED", "(not run here)"
                elif act == "SKIPPED":
                    status, act = "SKIPPED", "(g++ not found)"
                else:
                    status = "PASS" if same(exp, act) else "FAIL"
            counts[status] += 1
            mark = {"PASS": exp, "DOCUMENTED": exp + " †", "N/A": "n/a",
                    "SKIPPED": exp + " (skipped)",
                    "FAIL": f"{exp} ✗ got {act}"}[status]
            cells[(case["id"], lang)] = mark
            print(f"{case['id']:32} {lang:24} {exp:22} {str(act):22} {status}")

    print("-" * 110)
    print("  ".join(f"{k}: {v}" for k, v in counts.items()))

    langs = [l for l in LANG_ORDER if any(k[1] == l for k in cells)]
    lines = ["| case | " + " | ".join(langs) + " |", "|---|" + "---|" * len(langs)]
    for case in spec["cases"]:
        row = [cells.get((case["id"], l), "") for l in langs]
        lines.append(f"| **{case['id']}**<br>{case['question']} | " + " | ".join(row) + " |")
    lines += ["", "† documented expectation, not executed in this environment (no runtime available)."]
    (HERE / "matrix.md").write_text("\n".join(lines) + "\n")

    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
