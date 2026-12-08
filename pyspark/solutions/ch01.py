"""Chapter 1 odd-numbered solutions: comment-only answers."""

from common.registry import skip

for _n in ("1-1", "1-3", "1-5"):
    skip(__name__, _n, "Answer is a comment only (no code)", kind="solution")
