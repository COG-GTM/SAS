"""Chapter 20 odd-numbered solutions (SGPLOT on SASHELP.HEART).

SASHELP.HEART ships only with SAS and is not in this repository, so each function takes
the HEART table as an argument.  ``run_all`` and the tests call them with a small
synthetic stand-in that has the same columns (Status, Sex, Height, Weight, Cholesterol);
the charts therefore show made-up values.  Pass ``spark.read...`` of a real export of
SASHELP.HEART to reproduce the book output.
"""

import numpy as np

from common import charts
from common.registry import PARTIAL, solution
from common.report import Output
from common.session import get_spark

out = Output("sol20")
NOTE = "SASHELP.HEART is not available outside SAS; runs on a synthetic stand-in table with the same columns"


def heart_standin(n: int = 500, seed: int = 20):
    rng = np.random.default_rng(seed)
    sex = rng.choice(["Female", "Male"], n)
    height = np.where(sex == "Male", rng.normal(68.5, 2.6, n), rng.normal(63.5, 2.5, n)).round(2)
    weight = (height * 4.2 - 120 + rng.normal(0, 22, n)).round()
    chol = rng.normal(228, 44, n).round()
    status = rng.choice(["Alive", "Dead"], n, p=[0.62, 0.38])
    rows = [(str(a), str(b), float(c), float(d), float(e)) for a, b, c, d, e in zip(status, sex, height, weight, chol)]
    return get_spark().createDataFrame(
        rows, "Status string, Sex string, Height double, Weight double, Cholesterol double"
    )


@solution("20-1", PARTIAL, NOTE)
def solution_20_1(heart=None):
    t = "Bar Chart for the Variable Status"
    fig, data = charts.bar(heart or heart_standin(), "Status", title=t)
    return {"png": out.figure(fig, "20-1_vbar", t), "data": data}


@solution("20-3", PARTIAL, NOTE)
def solution_20_3(heart=None):
    t = "Mean Height by Sex"
    fig, data = charts.bar(
        heart or heart_standin(), "Sex", response="Height", stat="mean", horizontal=True, fill=False, title=t
    )
    return {"png": out.figure(fig, "20-3_hbar", t), "data": data}


@solution("20-5", PARTIAL, NOTE)
def solution_20_5(heart=None):
    t = "Scatter Plot with Regression Line and Confidence Limits"
    fig, data = charts.reg(heart or heart_standin(), "Height", "Weight", clm=True, cli=True, title=t)
    return {"png": out.figure(fig, "20-5_reg", t), "data": data}


@solution("20-7", PARTIAL, NOTE)
def solution_20_7(heart=None):
    t = "Demonstrating PBSPLINE Smoothing"
    fig, data = charts.smooth((heart or heart_standin()).limit(100), "Height", "Weight", method="spline", title=t)
    return {"png": out.figure(fig, "20-7_pbspline", t), "data": data}


@solution("20-9", PARTIAL, NOTE)
def solution_20_9(heart=None):
    t = "Histogram for Cholesterol"
    fig, data = charts.histogram(heart or heart_standin(), "Cholesterol", title=t)
    return {"png": out.figure(fig, "20-9_histogram", t), "data": data}


@solution("20-11", PARTIAL, NOTE)
def solution_20_11(heart=None):
    t = "Horizontal Box Plots"
    fig, data = charts.box(heart or heart_standin(), "Cholesterol", "Sex", horizontal=True, title=t)
    return {"png": out.figure(fig, "20-11_hbox", t), "data": data}
