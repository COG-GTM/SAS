"""Port of ``Create_Datasets.sas``: builds the LEARN library as Parquet.

Run ``python -m datasets.create_datasets`` from ``pyspark/``.  Temporary (WORK) data
sets that the book creates in the same program are available through ``work(name)``.

Data sets generated with SAS random-number functions (ASSIGN, HOSP, HOSP_DISCHARGE,
COLLEGE, FITNESS) use NumPy generators seeded with the same seeds.  SAS's RANUNI/RANNOR/
RAND streams cannot be reproduced outside SAS, so these tables have the same structure
and distributions as the SAS versions but different individual values.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql import types as T

from common import learn
from common.dates import SAS_EPOCH, sas_date
from common.datastep import with_n, N
from common.procs import rank
from common.sas_input import datalines, infile
from common.session import get_spark


def address():
    return datalines(
        get_spark(),
        "#1 Name $40. #2 Street $40. #3 @1 City $20. @21 State $2. @24 Zip $5.",
        """
ron   coDY
1178  HIGHWAY 480
camp   verde        tx 78010
jason Tran
123 lake  view drive
East  Rockaway      ny 11518
""",
        truncover=True,
    )


def chars():
    return datalines(
        get_spark(),
        "Height $ Weight $ Date : $10.",
        """
58 155 10/21/1950
63 200 5/6/2005
45 79 11/12/2004
""",
    )


def careless():
    return datalines(
        get_spark(),
        "Score Last_Name : $10. (Ans1-Ans3)($1.)",
        """
100 COdY Abc
65 sMITH CCd
95 scerbo DeD
""",
    )


def cleaning():
    df = datalines(
        get_spark(),
        "Letters $ Digits $ Both $",
        """
Apple 12345 XYZ123
Ice9 123X Abc.123
Help! 999 X1Y2Z3
""",
    )
    df = with_n(df).withColumn("Subject", F.col(N).cast("double"))
    return df.select("Subject", "Letters", "Digits", "Both")


def oneper():
    return datalines(
        get_spark(),
        "Subj : $3. Dx1-Dx3",
        """
001     450    430    410
002     250    240      .
003     410    250    500
004     240      .      .
""",
    )


def manyper(oneper_df: DataFrame):
    # DO Visit = 1 TO 3; IF MISSING(Dx{Visit}) THEN LEAVE; ... OUTPUT;
    arr = F.array(*[F.struct(F.lit(float(i)).alias("Visit"), F.col(f"Dx{i}").alias("Diagnosis")) for i in range(1, 4)])
    first_missing = F.array_position(F.transform(arr, lambda s: s["Diagnosis"].isNull()), True)
    kept = F.when(first_missing == 0, arr).otherwise(F.slice(arr, 1, first_missing - 1))
    return (
        with_n(oneper_df)
        .select(N, "Subj", F.explode(kept).alias("v"))
        .orderBy(N, "v.Visit")
        .select("Subj", "v.Visit", "v.Diagnosis")
    )


def school():
    return infile(
        get_spark(),
        r"c:\books\learning\school.txt",
        "@1 StudID $5. @6 Name $15. @21 Quiz1 3. @24 Quiz2 3. @27 Quiz3 3.",
        firstobs=3,
    )


def month_day_year():
    return datalines(
        get_spark(),
        "Month Day Year",
        """
10 21 1950
3 . 2005
5 7 2000
""",
    )


def sales():
    df = datalines(
        get_spark(),
        """EmpID : $4. Name & $15. Region : $5. Customer & $18. Date : mmddyy10.
                                   Item : $8. Quantity : 5. UnitCost : dollar9.""",
        """
1843 George Smith  North Barco Corporation  10/10/2006 144L 50 $8.99
1843 George Smith  South Cost Cutter's  10/11/2006 122 100 $5.99
1843 George Smith  North Minimart Inc.  10/11/2006 188S 3 $5,199
1843 George Smith  North Barco Corporation  10/15/2006 908X 1 $5,129
1843 George Smith  South Ely Corp.  10/15/2006 122L 10 $29.95
0177 Glenda Johnson  East Food Unlimited  9/1/2006 188X 100 $6.99
0177 Glenda Johnson  East Shop and Drop  9/2/2006 144L 100 $8.99
1843 George Smith  South Cost Cutter's  10/18/2006 855W 1 $9,109
9888 Sharon Lu  West Cost Cutter's  11/14/2006 122 50 $5.99
9888 Sharon Lu  West Pet's are Us  11/15/2006 100W 1000 $1.99
0017 Jason Nguyen  East Roger's Spirits  11/15/2006 122L 500 $39.99
0017 Jason Nguyen  South Spirited Spirits  12/22/2006 407XX 100 $19.95
0177 Glenda Johnson  North Minimart Inc.  12/21/2006 777 5 $10.500
0177 Glenda Johnson  East Barco Corporation  12/20/2006 733 2 $10,000
1843 George Smith  North Minimart Inc.  11/19/2006 188S 3 $5,199
""",
    )
    return df.withColumn("TotalSales", F.col("Quantity") * F.col("UnitCost")).drop("Date")


def medical():
    return datalines(
        get_spark(),
        """Patno : $3. Clinic & $15. VisitDate : mmddyy10. Weight : 3. HR : 3.
                                     DX : $3. Comment & $50.""",
        """
001 Mayo Clinic  10/21/2006 120 78 7 Patient has had a persistent cough for 3 weeks.
003 HMC  9/1/2006 166 58 8 Patient placed on beta-blockers on 7/1/2006
002 Mayo Clinic  10/01/2006 210 68 9 Patient has been on antibiotics for 10 days
004 HMC  11/11/2006 288 88 9 Patient advised to lose some weight
007 Mayo Clinic  5/1/2006 180 54 7 This patient is always under high stress
050 HMC  7/6/2006 199 60 123 Refer this patient to mental health for evaluation
""",
    )


def bicycles():
    df = datalines(
        get_spark(),
        "Country & $25. Model & $14. Manuf : $10. Units : 5. UnitCost : comma8.",
        """
USA  Road Bike  Trek 5000 $2,200
USA  Road Bike  Cannondale 2000 $2,100
USA  Mountain Bike  Trek 6000 $1,200
USA  Mountain Bike  Cannondale 4000 $2,700
USA  Hybrid  Trek 4500 $650
France  Road Bike  Trek 3400 $2,500
France  Road Bike  Cannondale 900 $3,700
France  Mountain Bike  Trek 5600 $1,300
France  Mountain Bike  Cannondale  800 $1,899
France  Hybrid  Trek 1100 $540
United Kingdom  Road Bike  Trek 2444 $2,100
United Kingdom  Road Bike  Cannondale  1200 $2,123
United Kingdom  Hybrid  Trek 800 $490
United Kingdom  Hybrid  Cannondale 500 $880
United Kingdom  Mountain Bike  Trek 1211 $1,121
Italy  Hybrid  Trek 700 $690
Italy  Road Bike  Trek 4500  $2,890
Italy  Mountain Bike  Trek 3400  $1,877
""",
    )
    return df.withColumn("TotalSales", F.col("Units") * F.col("UnitCost") / 1000)


def assign():
    rng = np.random.default_rng(1357)
    temp = get_spark().createDataFrame(
        [(float(s), float(rng.random())) for s in range(1, 37)], "Subject double, Group double"
    )
    return rank(temp, ["Group"], groups=3)


def survey():
    return infile(
        get_spark(), r"c:\books\learning\survey.txt", "ID : $3. Gender : $1. Age Salary (Ques1-Ques5)(: $1.)", pad=True
    )


def clinic():
    df = datalines(
        get_spark(),
        "ID : $5. VisitDate : mmddyy10. Dx : $3. HR SBP DBP",
        """
101 10/21/2005 4 68 120 80
255 9/1/2005 1 76 188 100
255 12/18/2005 1 74 180 95
255 2/1/2006 3 79 210 110
255 4/1/2006 3 72 180 88
101 2/25/2006 2 68 122 84
303 10/10/2006 1 72 138 84
409 9/1/2005 6 88 142 92
409 10/2/2005 1 72 136 90
409 12/15/2006 1 68 130 84
712 4/6/2006 7 58 118 70
712 4/15/2006 7 56 118 72
""",
    )
    return df.orderBy("ID", "VisitDate")


def hosp():
    """Simulated admissions (seeded NumPy stream instead of RANUNI(1234)/RANNOR(0))."""
    rng = np.random.default_rng(1234)
    base = dt.date(2002, 1, 1)
    rows, subject = [], 0
    for _ in range(1000):
        admit = int(rng.random() * 1200 + 15500)
        d = sas_date(admit)
        quarter = (d.year * 4 + (d.month - 1) // 3) - (base.year * 4)
        for _ in range(quarter):
            weekday = (sas_date(admit).weekday() + 1) % 7 + 1  # SAS WEEKDAY: 1 = Sunday
            if rng.random() < 0.1 and weekday == 1:
                admit += 1
            weekday = (sas_date(admit).weekday() + 1) % 7 + 1
            if rng.random() < 0.1 and weekday == 7:
                admit -= int(3 * rng.random() + 1)
            dob = int(25000 * rng.random() + (dt.date(1920, 1, 1) - SAS_EPOCH).days)
            discharge = admit + abs(10 * rng.standard_normal() + 1)
            subject += 1
            rows.append((sas_date(admit), float(quarter), sas_date(dob), sas_date(int(discharge)), float(subject)))
    return get_spark().createDataFrame(
        rows, "AdmitDate date, quarter double, DOB date, DischrDate date, Subject double"
    )


def hosp_discharge(hosp_df: DataFrame):
    # WHERE= is applied first; FIRSTOBS=208 OBS=217 then count the qualifying rows.
    df = hosp_df.select(F.col("Subject").alias("Patient"), F.col("DischrDate").alias("Discharge")).filter(
        F.col("Discharge").between(dt.date(2003, 1, 1), dt.date(2003, 12, 31))
    )
    df = with_n(df)
    return df.filter(F.col(N).between(208, 217)).orderBy(N).drop(N)


def health():
    return datalines(
        get_spark(),
        "Subj : $3. Height Weight",
        """
001 68 155
003 74 250
004 63 110
005 60 95
""",
    )


def demographic():
    return datalines(
        get_spark(),
        "Subj : $3. DOB : mmddyy10. Gender : $1. Name : $20.",
        """
001 10/15/1960 M Friedman
002 8/1/1955 M Stern
003 12/25/1988 F McGoldrick
005 5/28/1949 F Chien
""",
    )


def new_members():
    return datalines(
        get_spark(),
        "Subj : $3. Gender : $1. Name : $20. DOB : mmddyy10.",
        """
010 F Ostermeier 3/5/1977
013 M Brown 6/7/1999
""",
    )


def insurance():
    return datalines(
        get_spark(),
        "Name : $20. Type : $2.",
        """
Fridman F
Goldman P
Chein F
Stern P
""",
    )


def new_members_order():
    return datalines(
        get_spark(),
        "Name : $20. DOB : mmddyy10. Gender : $1. Subj : $3.",
        """
Ostermeier 3/5/1977 F 010
Brown 6/7/1999 M 013
""",
    )


def inventory():
    return datalines(
        get_spark(),
        "Model $ Price",
        """
M567 23.50
S888 12.99
L776 159.98
X999 29.95
M123 4.59
S776 1.99
""",
    )


def purchase():
    return datalines(
        get_spark(),
        "CustNumber Model $ Quantity",
        """
101 L776 1
102 M123 10
103 X999 2
103 M567 1
""",
    )


def newproducts():
    return datalines(
        get_spark(),
        "Model $ Price",
        """
L939 10.99
M135 .75
""",
    )


def demographic_id():
    return datalines(
        get_spark(),
        "ID : $3. DOB : mmddyy10. Gender : $1.",
        """
001 10/10/37 M
002 7/12/87 F
004 1/5/2000 M
005 6/4/1966 F
""",
    )


def survey1():
    return datalines(
        get_spark(),
        "Subj : $3. (Q1-Q5)($1.)",
        """
001 13542
002 55443
003 21211
004 35142
005 33333
""",
    )


def survey2():
    return datalines(
        get_spark(),
        "ID (Q1-Q5)(1.)",
        """
001 13542
002 55443
003 21211
004 35142
005 54545
""",
    )


def test_scores():
    return datalines(
        get_spark(),
        "ID $ Score1-Score3",
        """
1 90 95 98
2 78 77 75
3 88 91 92
""",
        lengths={"ID": 3},
    )


def upper():
    return datalines(
        get_spark(),
        "Name & $20. DOB : mmddyy10.",
        """
DANIEL FIELDS  01/03/1966
PATRICE HELMS  05/23/1988
THOMAS CHIEN  11/12/2000
""",
    )


def psych():
    return datalines(
        get_spark(),
        "ID : $3. Ques1-Ques10 Score1-Score5",
        """
001 1 3 2 4 5 4 3 4 5 4 90 92 93 90 88
002 3 3 . . 3 4 5 5 1 . 95 . . 86 85
003 . . . . 5 5 4 4 3 3 88 87 86 85 84
004 5 3 4 5 . 5 4 3 3 . 78 78 82 84 .
005 5 4 3 2 1 1 2 3 4 5 92 93 94 95 99
""",
    )


def char_num():
    return datalines(
        get_spark(),
        "Age $ Weight $ SS Zip",
        """
23 155 132423222 08822
56 220 123457777 90210
74 95  012003004 78010
""",
    )


def stocks():
    # DO Date = '01Jan2017'd TO '31Jan2017'd; INPUT Price @@; OUTPUT; END;
    tokens = """34 35 39 30 35 35 37 38 39 45 47 52
39 40 51 52 45 47 48 50 50 51 52 53
55 42 41 40 46 55 52""".split()
    rows = [(dt.date(2017, 1, 1) + dt.timedelta(days=i), float(p)) for i, p in enumerate(tokens)]
    return get_spark().createDataFrame(rows, "Date date, Price double")


def names_and_more():
    return datalines(
        get_spark(),
        "Name $20. Phone & $14. Height & $10. Mixed & $8.",
        """
Roger   Cody        (908)782-1234  5ft. 10in.  50 1/8
Thomas  Jefferson   (315) 848-8484  6ft. 1in.  23 1/2
Marco Polo          (800)123-4567  5Ft. 6in.  40
Brian Watson        (518)355-1766  5ft. 10in  89 3/4
Michael DeMarco     (445)232-2233  6ft.       76 1/3
""",
    )


def phone():
    return datalines(
        get_spark(),
        "Phone $20.",
        """
(908)232-4856
210.343.4757
(516)  343 - 9293
9342342345
""",
    )


def study():
    return datalines(
        get_spark(),
        "Subj : $3. Group : $1. Dose : $4. Weight : $8. Subgroup",
        """
001 A Low 220lbs. 2
002 A High 90Kg.  1
003 B Low 88kg    1
004 B High 165lbs. 2
005 A Low 88kG 1
""",
    )


def errors():
    return datalines(
        get_spark(),
        "Subj : $3. PartNumber $ Name & $20.",
        """
001 L1232 Nichole Brown
0a2 L887X Fred Beans
003 12321 Alfred 2 Nice
004 abcde Mary Bumpers
X89 8888S Gill Sandford
""",
    )


def expose():
    return datalines(
        get_spark(),
        "Worker $ Year JobCode : $1.",
        """
 001      1944     B
 002      1948     E
 003      1947     C
 005      1945     A
 006      1948     D
""",
    )


def mixed():
    return datalines(
        get_spark(),
        "Name & $20. ID",
        """
Daniel Fields  123
Patrice Helms  233
Thomas chien  998
""",
    )


def mixed_units():
    return datalines(
        get_spark(),
        "Weight : $10. Height : $10.",
        """
100Kgs. 59in
180lbs 60inches
88kg 150cm.
50KGS 160CM
""",
    )


def social():
    spark = get_spark()
    social1 = datalines(
        spark,
        "SS1 $11.",
        """
123-45-6789
001-34-9876
007-77-6767
102-43-9182
""",
    )
    social2 = datalines(
        spark,
        "SS2 $11.",
        """
123-45-6789
001-43-9876
007-77-6767
485-46-1182
102-43-9188
""",
    )
    return with_n(social1, "_a").crossJoin(with_n(social2, "_b")).orderBy("_a", "_b").drop("_a", "_b")


def spss():
    return datalines(
        get_spark(),
        "Height Weight Age HR Chol Name : $20.",
        """
68 178 55 68 210 Smith
999 200 999 999 290 Orlando
72 999 29 79 999 Ramos
""",
    )


def personal():
    return datalines(
        get_spark(),
        "#1 SS $11. Gender : $1. AcctNum : $5. DOB : mmddyy10. #2 (Food1-Food8)(: $10.)",
        """
123-45-6789 M 0192M 11/15/1949
Eggs Pancakes Sausage Toast Milk Coffee Beef Chicken
013-54-9388 F 9981S 1/2/1981
Pancakes Milk Chicken
112-11-1309 M 1322M 03/29/1988
Beef Toast Eggs Coffee
778-44-4655 F 9899M 7/4/1981
Pancakes Sausauge Coffee Beef
445-45-4455 M 2938S 8/9/1977
Tea Toast
""",
        missover=True,
    )


def nines():
    return datalines(
        get_spark(),
        "x y z (Char1-Char3)(:$1.) a1-a5",
        """
1 2 3 a b c 99 88 77 66 55
2 999 999 d c e 999 7 999
10 20 999 b b b 999 999 999 33 44
""",
        missover=True,
    )


def blood():
    return infile(
        get_spark(),
        r"c:\books\learning\blood.txt",
        "Subject Gender BloodType AgeGroup WBC RBC Chol",
        truncover=True,
        lengths={"Gender": 6, "BloodType": 2, "AgeGroup": 5},
    )


def bloodpressure():
    return datalines(
        get_spark(),
        "Gender : $1. Age SBP DBP",
        """
M 23 144 90
F 68 110 62
M 55 130 80
F 28 120 70
M 35 142 82
M 45 150 96
F 48 138 88
F 78 132 76
""",
    )


def numeric():
    return datalines(
        get_spark(),
        "Date : mmddyy10. Age Cost",
        """
10/15/2000 23 12345
11/12/1923 55 39393
""",
    )


def codes():
    return datalines(
        get_spark(),
        "ICD9 : $5. Description & $21.",
        """
020 Plague
022 Anthrax
390 Rheumatic fever
410 Myocardial infarction
493 Asthma
540 Appendicitis
""",
    )


def college():
    """Simulated students (seeded NumPy stream instead of RANUNI(123456)/RANNOR(0))."""
    rng = np.random.default_rng(123456)
    rows = []
    for _ in range(100):
        student = f"{round(rng.random() * 10000):05d}"
        gender = "M" if rng.random() < 0.4 else "F"
        if rng.random() < 0.3:
            size = "S"
        elif rng.random() < 0.7:
            size = "M"
        else:
            size = "L"
        scholarship = "Y" if rng.random() < 0.2 else "N"
        gpa = min(round(rng.standard_normal() * 0.5 + 3.5, 2), 4.0)
        rank_ = float(int(rng.random() * 60 + 41))
        if rng.random() < 0.1:
            rank_ = None
        if rng.random() < 0.05:
            size = None
        if rng.random() < 0.05:
            gpa = None
        rows.append((student, gender, size, scholarship, gpa, rank_))
    return get_spark().createDataFrame(
        rows, "StudentID string, Gender string, SchoolSize string, Scholarship string, GPA double, ClassRank double"
    )


def fitness():
    """Simulated fitness data (NumPy stream seeded with the STREAMINIT seed 13579246)."""
    rng = np.random.default_rng(13579246)
    rows = []
    for subj in range(1, 101):
        time_mile = round(rng.normal(8, 2), 1)
        if time_mile < 4.5:
            time_mile += 4
        rest = 40 + int(2 * time_mile) + rng.normal(5, 5)
        max_pulse = float(int(rest + rng.normal(100, 5)))
        rows.append((float(subj), float(time_mile), float(rest), max_pulse))
    return get_spark().createDataFrame(rows, "Subj double, TimeMile double, RestPulse double, MaxPulse double")


def grades():
    return infile(get_spark(), r"c:\books\learning\numgrades.txt", "ID $ Grade @@")


def gym():
    return infile(get_spark(), r"c:\books\learning\gym.txt", "Subj : $3. Date : mmddyy10. Fee", truncover=True)


def dxcodes():
    return datalines(
        get_spark(),
        "Dx $ Description & $20.",
        """
01 Cold
02 Flu
03 Headache
04 Heart Failure
05 Hypertension
06 Psychiatric Problem
07 Laceration
08 Blood Sugar Problems
09 Cough
10 Difficulty Breathing
""",
    )


def wide():
    return datalines(
        get_spark(),
        "Subj $ X1-X5 Y1-Y5",
        """
001 8 5 6 5 4 10 20 30 40 50
002 7 5 6 4 5 11 33 29 34 56
003 2 2 4 5 6 22 38 21 20 34
""",
    )


def endofyear():
    return datalines(
        get_spark(),
        "#1 ID Pay1-Pay12 #2 Extra1-Extra12",
        """
001 3000 3000 3400 . 3500 3500 3600 3600 3700 3700 3800 .
500 . . . . 400 . . . . . 100
002 . . . . . . . . . . . .
. . . . . . . . . . . .
003 2300 2300 2300 2300 2300 2400 2400 2400 2400 2400 2400 2400
. . . . . . . . . . . .
""",
    )


def narrow():
    # INPUT Subj $ @; DO Time = 1 TO 5; INPUT Score @@; OUTPUT; END;
    text = """001 7 6 5 5 4
002 8 7 6 6 6
003 8 7 6 6 5"""
    rows = []
    for line in text.splitlines():
        subj, *scores = line.split()
        rows += [(subj, float(t), float(s)) for t, s in enumerate(scores, 1)]
    return get_spark().createDataFrame(rows, "Subj string, Time double, Score double")


def dailyprices():
    # INPUT Symbol $ @; DO Date = '01jan2007'd TO '05jan2007'd; INPUT Price @; IF NOT MISSING(Price) THEN OUTPUT;
    text = """CSCO 19.75 20 20.5 21 .
IBM 76 78 75 79 81
LU 2.55 2.53 . . .
AVID 41.25 . . . .
BAC 51 51 51.2 49.9 52.1"""
    rows = []
    for line in text.splitlines():
        symbol, *prices = line.split()
        for i, p in enumerate(prices):
            if p != ".":
                rows.append((symbol[:4], dt.date(2007, 1, 1) + dt.timedelta(days=i), float(p)))
    return get_spark().createDataFrame(rows, "Symbol string, Date date, Price double")


def left():
    return datalines(
        get_spark(),
        "Subj $ Height Weight",
        """
001 68 155
002 75 220
003 65 99
005 79 266
006 70 190
009 61 122
""",
    )


def right():
    return datalines(
        get_spark(),
        "Subj $ Salary",
        """
001 46000
003 67900
004 28200
005 98202
006 88000
007 57200
""",
    )


def missing():
    return datalines(
        get_spark(),
        "A $ B $ C $",
        """
X Y Z
X Y Y
Z Z Z
X X .
Y Z .
X . .
""",
    )


def first():
    return datalines(
        get_spark(),
        "Subj $ x y z",
        """
001 10 20 30
002 11 21 31
004 12 14 15
""",
    )


def second():
    return datalines(
        get_spark(),
        "Subj $ z y x",
        """
001 33 44 55
002 60 70 80
003 80 90 100
004 777 888 999
""",
    )


def grouping():
    return datalines(
        get_spark(),
        "X @@",
        """
2 4 5 2 4 5 3 4 5 3 . 6
""",
    )


# --------------------------------------------------------------------------- WORK tables
def _one():
    return datalines(
        get_spark(),
        "ID Name Weight",
        """
7 Adams 210
1 Smith 190
2 Schneider 110
4 Gregory 90
""",
        lengths={"ID": 3, "Name": 12},
    )


def _two():
    return datalines(
        get_spark(),
        "ID Name Weight",
        """
9 Shea 120
3 O'Brien 180
5 Bessler 207
""",
        lengths={"ID": 3, "Name": 12},
    )


def _three():
    return datalines(
        get_spark(),
        "ID Gender Name",
        """
10 M Horvath
15 F Stevens
20 M Brown
""",
        lengths={"ID": 3, "Gender": 1, "Name": 12},
    )


def _employee():
    return datalines(
        get_spark(),
        "ID Name",
        """
7 Adams
1 Smith
2 Schneider
4 Gregory
5 Washington
""",
        lengths={"ID": 3, "Name": 12},
    )


def _hours():
    return datalines(
        get_spark(),
        "ID JobClass Hours",
        """
1 A 39
4 B 44
9 B 57
5 A 35
""",
        lengths={"ID": 3, "JobClass": 1},
    )


def _bert():
    return datalines(
        get_spark(),
        "ID $ X",
        """
123 90
222 95
333 100
""",
    )


def _ernie():
    return datalines(
        get_spark(),
        "EmpNo $ Y",
        """
123 200
222 205
333 317
""",
    )


def _division1():
    return datalines(
        get_spark(),
        "SS DOB : mmddyy10. Gender : $1.",
        """
111223333 11/14/1956 M
123456789 5/17/1946 F
987654321 4/1/1977 F
""",
    )


def _division2():
    return datalines(
        get_spark(),
        "SS : $11. JobCode : $3. Salary : comma8.0",
        """
111-22-3333 A10 $45,123
123-45-6789 B5 $35,400
987-65-4321 A20 $87,900
""",
    )


def _oscar():
    return datalines(
        get_spark(),
        "ID $ Y",
        """
123  200
123  250
222  205
333  317
333  400
333  500
""",
    )


def _prices():
    return datalines(
        get_spark(),
        "ItemCode Description & Price",
        """
150 50 foot hose  19.95
175 75 foot hose  29.95
200 greeting card  1.99
204 25 lb. grass seed  18.88
208 40 lb. fertilizer  17.98
""",
        lengths={"ItemCode": 3, "Description": 17},
        types={"Price": T.DoubleType()},
    )


def _new15dec2017():
    return datalines(
        get_spark(),
        "ItemCode Price",
        """
204 17.87
175 25.11
208 .
""",
        lengths={"ItemCode": 3},
        types={"Price": T.DoubleType()},
    )


def _many_one():
    return datalines(
        get_spark(),
        "ID X",
        """
123   90
123   80
222   95
333  100
333  150
333  200
""",
    )


def _many_two():
    return datalines(
        get_spark(),
        "ID Y",
        """
123  3
123  4
123  5
222  6
333  7
333  8
""",
    )


def _truncate():
    df = datalines(
        get_spark(),
        "Age Weight Cost",
        """
18.8 100.7 98.25
25.12 122.4 5.99
64.99 188 .0001
""",
    )
    return (
        df.withColumn("Age", F.floor("Age").cast("double"))
        .withColumn("WtKg", F.round(F.col("Weight") / 2.2, 1))
        .withColumn("Weight", F.round("Weight"))
        .withColumn("Next_Dollar", F.ceil("Cost").cast("double"))
    )


WORK = {
    "one": _one,
    "two": _two,
    "three": _three,
    "employee": _employee,
    "hours": _hours,
    "bert": _bert,
    "ernie": _ernie,
    "division1": _division1,
    "division2": _division2,
    "oscar": _oscar,
    "prices": _prices,
    "new15dec2017": _new15dec2017,
    "many_one": _many_one,
    "many_two": _many_two,
    "truncate": _truncate,
}


def work(name: str) -> DataFrame:
    """Temporary data sets that Create_Datasets.sas builds in the WORK library."""
    return WORK[name.lower()]()


SIMPLE = [
    address,
    chars,
    careless,
    cleaning,
    oneper,
    school,
    month_day_year,
    sales,
    medical,
    bicycles,
    assign,
    survey,
    clinic,
    hosp,
    health,
    demographic,
    new_members,
    insurance,
    new_members_order,
    inventory,
    purchase,
    newproducts,
    demographic_id,
    survey1,
    survey2,
    test_scores,
    upper,
    psych,
    char_num,
    stocks,
    names_and_more,
    phone,
    study,
    errors,
    expose,
    mixed,
    mixed_units,
    social,
    spss,
    personal,
    nines,
    blood,
    bloodpressure,
    numeric,
    codes,
    college,
    fitness,
    grades,
    gym,
    dxcodes,
    wide,
    endofyear,
    narrow,
    dailyprices,
    left,
    right,
    missing,
    first,
    second,
    grouping,
]


def main() -> list[str]:
    """Build every LEARN table; returns the table names written."""
    written = []
    for build in SIMPLE:
        learn.save(build(), build.__name__)
        written.append(build.__name__)
    learn.save(manyper(learn.load("oneper")), "manyper")
    learn.save(hosp_discharge(learn.load("hosp")), "hosp_discharge")
    written += ["manyper", "hosp_discharge"]
    return written


if __name__ == "__main__":
    names = main()
    print(f"Wrote {len(names)} LEARN tables to {learn.path('')}")
