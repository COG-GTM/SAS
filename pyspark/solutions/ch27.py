"""Chapter 27 odd-numbered solutions (Perl regular expressions)."""

from chapters.ch27 import PHONES, _invalid
from common.registry import solution


@solution("27-1")
def solution_27_1():
    """License plates matching [A-Z]ddd."""
    return _invalid(
        "Plate_No $10.",
        "\nABC123\nSASMAN\nSASJEDI\n345XYZ\nlow987\nWWW999\n",
        "Plate_No",
        r"[A-Z]\d\d\d",
        "Plate number",
        "sol27-1",
        "List of Non-standard Phone Numbers",
    )


@solution("27-3")
def solution_27_3():
    """Phone numbers in ddd.ddd.dddd form."""
    return _invalid(
        "Phone $13.",
        PHONES,
        "Phone",
        r"\d\d\d\.\d\d\d\.\d\d\d\d",
        "Phone number",
        "sol27-3",
        "List of Non-standard Phone Numbers",
    )
