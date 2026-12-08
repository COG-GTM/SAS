"""Chapter 17: Counting Frequencies (PROC FREQ)."""

from pyspark.sql import functions as F

from common import learn
from common.formats import ValueFormat, put_col, value_format
from common.procs import crosstab, freq
from common.registry import program
from common.report import Output
from common.sas_input import datalines
from common.session import get_spark
from datasets.learn_formats import TABLE_FORMATS

out = Output("ch17")
QUES = ["Ques1", "Ques2", "Ques3"]
SURVEY_FORMATS = {
    c: f if isinstance(f, ValueFormat) else (lambda col, f=f: put_col(col, f))
    for c, f in TABLE_FORMATS["survey"].items()
}
GENDER = value_format("$Gender", "'F' = 'Female' 'M' = 'Male'")
LIKERT = value_format(
    "$Likert",
    """'1' = 'Strongly disagree' '2' = 'Disagree' '3' = 'No opinion'
                                    '4' = 'Agree' '5' = 'Strongly agree'""",
)
AGEGROUP = value_format("AgeGroup", "low-<30 = 'Less than 30' 30-<60 = '30 to 59' 60-high = '60 and higher'")
AGREE = value_format("$Agree_Disagree", "'1','2' = 'Generally disagree' '3' = 'No opinion' '4','5' = 'Generally agree'")
TWO_FIRST = value_format("Two", "low-3 = 'Group 1' 4-5 = 'Group 2' other = 'Other values'")
TWO = value_format("Two", "low-3 = 'Group 1' 4-5 = 'Group 2' . = 'Missing' other = 'Other values'")
COLORS = value_format("Colors", "1 = 'Yellow' 2 = 'Blue' 3 = 'Red' 4 = 'Green' . = 'Missing'")


def _tables(df, specs, section, title, nocum=False, nopercent=False, **kw):
    tables = {}
    for var, fmt in specs:
        t, nmiss = freq(df, var, fmt=fmt, **kw)
        if nocum:
            t = t.drop("CumFrequency", "CumPercent")
        if nopercent:
            t = t.drop("Percent", "CumPercent")
        out.table(t, f"{section}_{var}", title, note=f"Frequency Missing = {nmiss}" if nmiss else None)
        tables[var] = t
    return tables


@program("17-1")
def program_17_1():
    """PROC FREQ with all the defaults (every variable)."""
    survey = learn.load("survey")
    return _tables(
        survey, [(c, SURVEY_FORMATS.get(c)) for c in survey.columns], "17-1", "PROC FREQ with all the Defaults"
    )


@program("17-2")
def program_17_2():
    """TABLES statement with NOCUM."""
    return _tables(
        learn.load("survey"),
        [(c, SURVEY_FORMATS[c]) for c in ["Gender"] + QUES],
        "17-2",
        "Adding a TABLES Statement and the NOCUM Tables Option",
        nocum=True,
    )


@program("17-3")
def program_17_3():
    """Formats in PROC FREQ."""
    return _tables(
        learn.load("survey"), [("Gender", GENDER)] + [(q, LIKERT) for q in QUES], "17-3", "Adding Formats", nocum=True
    )


@program("17-4")
def program_17_4():
    """Formats to create groups."""
    return _tables(
        learn.load("survey"),
        [("Age", AGEGROUP), ("Ques5", AGREE)],
        "17-4",
        "Using Formats to Create Groups",
        nocum=True,
        nopercent=True,
    )


@program("17-5")
def program_17_5():
    """Grouping values (missing values are still excluded)."""
    return _tables(
        learn.load("grouping"), [("X", TWO_FIRST)], "17-5", "Grouping Values (First Try)", nocum=True, nopercent=True
    )


@program("17-6")
def program_17_6():
    """Format with a label for missing values."""
    return {"format": TWO}


@program("17-7")
def program_17_7():
    """Without and with the MISSING option."""
    g = learn.load("grouping")
    without = _tables(g, [("X", TWO)], "17-7_without", "PROC FREQ Without the MISSING Option")
    with_ = _tables(g, [("X", TWO)], "17-7_with", "PROC FREQ With the MISSING Option", missing=True)
    return {"without": without["X"], "with": with_["X"]}


@program("17-8")
def program_17_8():
    """Default (internal) order."""
    return _tables(
        datalines(get_spark(), "Color @@", "3 4 1 2 3 3 3 1 2 2\n"),
        [("Color", COLORS)],
        "17-8",
        "Default Order (Internal)",
        nocum=True,
        nopercent=True,
        missing=True,
    )


@program("17-9")
def program_17_9():
    """ORDER=FORMATTED, DATA and FREQ."""
    t = datalines(get_spark(), "Color @@", "3 4 1 2 3 3 3 1 2 2\n")
    res = {}
    for order, title in (("formatted", "ORDER = Formatted"), ("data", "ORDER = Data"), ("freq", "ORDER = Freq")):
        res[order] = _tables(t, [("Color", COLORS)], f"17-9_{order}", title, nocum=True, nopercent=True, order=order)[
            "Color"
        ]
    return res


@program("17-10")
def program_17_10():
    """Two-way table."""
    t = crosstab(learn.load("blood"), "Gender", "BloodType")
    out.table(t, "17-10", "A Two-way Table of Gender by Blood Type")
    return {"table": t}


@program("17-11")
def program_17_11():
    """Three-way table: one AgeGroup x BloodType table per Gender (counts only)."""
    blood = learn.load("blood").filter(F.col("Gender").isNotNull())
    layers = {}
    for (g,) in blood.select("Gender").distinct().orderBy("Gender").collect():
        layers[g] = crosstab(blood.filter(F.col("Gender") == g), "AgeGroup", "BloodType").select(
            "AgeGroup", "BloodType", "Frequency"
        )
    out.tables([(f"Gender={g}", t) for g, t in layers.items()], "17-11", "Example of a Three-way Table")
    return layers
