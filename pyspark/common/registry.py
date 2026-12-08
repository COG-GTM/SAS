"""Book-program registry used by the test-suite, ``run_all`` and MIGRATION.md."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

MIGRATED, PARTIAL, SKIPPED = "migrated", "partial", "skipped"


@dataclass
class Program:
    module: str
    number: str  # e.g. "3-1"
    func: Callable | None
    status: str
    note: str = ""
    kind: str = "program"  # "program" (book) or "solution" (odd-numbered exercise)

    @property
    def name(self) -> str:
        return self.func.__name__ if self.func else ""


REGISTRY: list[Program] = []


def program(number: str, status: str = MIGRATED, note: str = "", kind: str = "program"):
    """Register a function as the port of SAS program ``number``."""

    def wrap(func):
        REGISTRY.append(Program(func.__module__, number, func, status, note, kind))
        func.sas_program = number
        return func

    return wrap


def solution(number: str, status: str = MIGRATED, note: str = ""):
    return program(number, status, note, kind="solution")


def skip(module: str, number: str, reason: str, kind: str = "program") -> None:
    """Record a SAS program that is intentionally not ported."""
    REGISTRY.append(Program(module, number, None, SKIPPED, reason, kind))
