"""Chapter 20: Introducing SAS ODS Statistical Graphics (PROC SGPLOT -> matplotlib PNG)."""

import numpy as np
from pyspark.sql import functions as F

from common import charts, learn
from common.datastep import N, lag, sas_mean, with_n
from common.registry import program
from common.report import Output

out = Output("ch20")


def _save(name, title, fig, data):
    return {"png": out.figure(fig, name, title), "data": data}


@program("20-1")
def program_20_1():
    """VBAR."""
    t = "Vertical Bar Chart Example"
    return _save("20-1_vbar", t, *charts.bar(learn.load("blood"), "BloodType", title=t))


@program("20-2")
def program_20_2():
    """HBAR with NOFILL."""
    t = "Horizontal Bar Chart Example"
    return _save("20-2_hbar", t, *charts.bar(learn.load("blood"), "BloodType", horizontal=True, fill=False, title=t))


@program("20-3")
def program_20_3():
    """VBAR with GROUP= (stacked)."""
    t = "Vertical Bar Chart Example (two variables)"
    return _save("20-3_vbar_group", t, *charts.bar(learn.load("blood"), "Gender", group="BloodType", title=t))


@program("20-4")
def program_20_4():
    """VBAR of a response statistic (mean Chol)."""
    t = "Vertical Bar Chart Displayig a Response Variable"
    return _save(
        "20-4_vbar_mean",
        t,
        *charts.bar(learn.load("blood"), "BloodType", response="Chol", stat="mean", fill=False, title=t),
    )


@program("20-5")
def program_20_5():
    """SCATTER."""
    t = "Simple Scatter Plot"
    return _save("20-5_scatter", t, *charts.scatter(learn.sashelp("iris"), "PetalWidth", "PetalLength", title=t))


@program("20-6")
def program_20_6():
    """REG with CLM and CLI."""
    t = "Scatter Plot with a Regression Line and Confidence Intervals"
    return _save(
        "20-6_reg", t, *charts.reg(learn.sashelp("iris"), "PetalWidth", "PetalLength", clm=True, cli=True, title=t)
    )


def _moving_average():
    df = with_n(learn.load("stocks"))
    df = (
        df.withColumn("Previous", lag("Price"))
        .withColumn("Two_Back", lag("Price", 2))
        .withColumn("Moving", F.when(F.col(N) >= 3, sas_mean("Price", "Previous", "Two_Back")))
    )
    return df.orderBy(N).drop(N)


@program("20-7")
def program_20_7():
    """Two SERIES plots (price and 3-day moving average)."""
    df = _moving_average()
    t = "Series Plot"
    pdf = df.select("Date", "Price", "Moving").toPandas()
    fig, ax = charts.new(t, "Date", "Price")
    ax.plot(pdf["Date"], pdf["Price"], color=charts.COLORS[0], label="Price")
    ax.plot(pdf["Date"], pdf["Moving"], color=charts.COLORS[1], label="Moving")
    ax.legend()
    fig.autofmt_xdate()
    return {"moving_average": df, "png": out.figure(fig, "20-7_series", t)}


@program("20-8", note="Penalized B-spline drawn with a SciPy smoothing spline")
def program_20_8():
    """PBSPLINE."""
    t = "Smooth Curve - Splines"
    return _save(
        "20-8_pbspline", t, *charts.smooth(learn.sashelp("iris"), "PetalWidth", "PetalLength", method="spline", title=t)
    )


@program("20-9")
def program_20_9():
    """LOESS."""
    t = "Smooth Curve - LOESS Method"
    return _save(
        "20-9_loess", t, *charts.smooth(learn.sashelp("iris"), "PetalWidth", "PetalLength", method="loess", title=t)
    )


@program("20-10")
def program_20_10():
    """HISTOGRAM with a normal DENSITY curve."""
    t = "Histogram with a Normal Curve Overlaid"
    return _save("20-10_histogram", t, *charts.histogram(learn.load("blood"), "RBC", density="normal", title=t))


@program("20-11")
def program_20_11():
    """HBOX."""
    t = "Simple Box Plot"
    return _save("20-11_hbox", t, *charts.box(learn.load("blood"), "RBC", horizontal=True, title=t))


@program("20-12")
def program_20_12():
    """HBOX with GROUP=BloodType."""
    t = "Box Plot with a Grouping Variable"
    return _save("20-12_hbox_group", t, *charts.box(learn.load("blood"), "RBC", "BloodType", horizontal=True, title=t))


@program("20-13")
def program_20_13():
    """Overlaid VBARs with transparency."""
    t = "Demonstrating Overlays and Transparency"
    wide = charts.bar_data(learn.sashelp("iris"), "Species", "PetalWidth", "mean").rename(
        columns={"value": "PetalWidth"}
    )
    wide["PetalLength"] = charts.bar_data(learn.sashelp("iris"), "Species", "PetalLength", "mean")["value"]
    fig, ax = charts.new(t, "Species", "Mean")
    pos = np.arange(len(wide))
    ax.bar(pos, wide["PetalWidth"], 0.8, color=charts.COLORS[0], label="PetalWidth (Mean)")
    ax.bar(pos, wide["PetalLength"], 0.3, color=charts.COLORS[1], alpha=0.8, label="PetalLength (Mean)")
    ax.set_xticks(pos, wide["Species"])
    ax.legend()
    return {"data": wide, "png": out.figure(fig, "20-13_overlay", t)}
