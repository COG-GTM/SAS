"""Run every ported program: ``python run_all.py [ch03 ch04 ... | solutions]``."""

from __future__ import annotations

import importlib
import pkgutil
import sys
import time
import traceback

from pyspark.sql import DataFrame

import chapters
import solutions
from common.registry import REGISTRY


def modules(selected: list[str] | None = None) -> list[str]:
    names = [f"chapters.{m.name}" for m in pkgutil.iter_modules(chapters.__path__)]
    names += [f"solutions.{m.name}" for m in pkgutil.iter_modules(solutions.__path__)]
    if selected:
        names = [n for n in names if any(n.endswith(s) or n.startswith(s) for s in selected)]
    return sorted(names)


def main(argv: list[str]) -> int:
    failures = 0
    for name in modules(argv):
        importlib.import_module(name)
        for prog in [p for p in REGISTRY if p.module == name and p.func]:
            start = time.time()
            try:
                for value in (prog.func() or {}).values():
                    if isinstance(value, DataFrame):
                        value.collect()
                print(f"ok    {name:22} {prog.number:7} {prog.name} ({time.time() - start:.1f}s)")
            except Exception:  # noqa: BLE001
                failures += 1
                print(f"FAIL  {name:22} {prog.number:7} {prog.name}")
                traceback.print_exc()
    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
