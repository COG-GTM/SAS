"""Chapter 3: Reading Raw Data from External Files."""

from common.dates import sas_number
from common.paths import data_file
from common.registry import program
from common.report import Output
from common.sas_input import datalines, infile
from common.session import get_spark

out = Output("ch03")
LIST_FORMATS = {"DOB": "date9.", "Salary": "dollar8."}


@program("3-1")
def program_3_1():
    """List input from a blank-delimited file."""
    df = infile(get_spark(), r"C:\books\learning\Mydata.txt", "Gender $ Age Height Weight")
    out.print(df, "3-1", "Listing of data set Demographics")
    return {"demographics": df}


@program("3-2")
def program_3_2():
    """Comma-separated values with the DSD option."""
    return {
        "demographics": infile(get_spark(), r"C:\books\learning\Mydata.csv", "Gender $ Age Height Weight", dsd=True)
    }


@program("3-3")
def program_3_3():
    """FILENAME statement (a fileref is just a Python variable)."""
    preston = data_file(r"C:\books\learning\Mydata.csv")
    return {"demographics": infile(get_spark(), preston, "Gender $ Age Height Weight", dsd=True)}


@program("3-4")
def program_3_4():
    """Instream data with DATALINES."""
    return {
        "demographic": datalines(
            get_spark(),
            "Gender $ Age Height Weight",
            """
M 50 68 155
F 23 60 101
M 65 72 220
F 35 65 133
M 15 71 166
""",
        )
    }


@program("3-5")
def program_3_5():
    """DATALINES with the DSD option."""
    return {
        "demographics": datalines(
            get_spark(),
            "Gender $ Age Height Weight",
            """
"M",50,68,155
"F",23,60,101
"M",65,72,220
"F",35,65,133
 "M",15,71,166
""",
            dsd=True,
        )
    }


@program("3-6")
def program_3_6():
    """Column input."""
    df = infile(get_spark(), r"C:\books\learning\Bank.txt", "Subj $ 1-3 DOB $ 4-13 Gender $ 14 Balance 15-21")
    out.print(df, "3-6", "Listing of Financial")
    return {"financial": df}


@program("3-7")
def program_3_7():
    """Formatted input with column pointers."""
    df = infile(
        get_spark(), r"C:\books\learning\Bank.txt", "@1 Subj $3. @4 DOB mmddyy10. @14 Gender $1. @15 Balance 7."
    )
    out.print(df.withColumn("DOB", sas_number("DOB")), "3-7", "Listing of Financial")
    return {"financial": df}


@program("3-8")
def program_3_8():
    """PROC PRINT with MMDDYY10. and DOLLAR11.2 formats."""
    df = infile(
        get_spark(), r"C:\books\learning\Bank.txt", "@1 Subj $3. @4 DOB mmddyy10. @14 Gender $1. @15 Balance 7."
    )
    out.print(df, "3-8", "Listing of Financial", formats={"DOB": "mmddyy10.", "Balance": "dollar11.2"})
    return {"financial": df}


@program("3-9")
def program_3_9():
    """PROC PRINT with DATE9. and DOLLAR11.2 formats."""
    df = infile(
        get_spark(), r"C:\books\learning\Bank.txt", "@1 Subj $3. @4 DOB mmddyy10. @14 Gender $1. @15 Balance 7."
    )
    out.print(df, "3-9", "Listing of Financial", formats={"DOB": "date9.", "Balance": "dollar11.2"})
    return {"financial": df}


_LIST_SPEC = "Subj : $3. Name : $20. DOB : mmddyy10. Salary : dollar8."


@program("3-10")
def program_3_10():
    """Informats with the colon modifier on a CSV file."""
    df = infile(get_spark(), r"C:\books\learning\List.csv", _LIST_SPEC, dsd=True)
    out.print(df, "3-10", "List_Example", formats=LIST_FORMATS)
    return {"list_example": df}


@program("3-11")
def program_3_11():
    """INFORMAT statement instead of modifiers (same result as 3-10)."""
    return {"list_example": infile(get_spark(), r"C:\books\learning\List.csv", _LIST_SPEC, dsd=True)}


@program("3-12")
def program_3_12():
    """Ampersand modifier for values containing single blanks."""
    df = infile(get_spark(), r"C:\books\learning\list.txt", "Subj : $3. Name & $20. DOB : mmddyy10. Salary : dollar8.")
    out.print(df, "3-12", "List_Example", formats=LIST_FORMATS)
    return {"list_example": df}
