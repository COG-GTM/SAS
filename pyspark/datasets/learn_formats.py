"""The permanent format catalog (``proc format library=learn``) from Create_Datasets.sas."""

from common.formats import value_format

# SURVEY formats (the first $GENDER definition; COLLEGE later replaces $GENDER in the catalog).
GENDER_SURVEY = value_format("$gender", "'M' = 'Male' 'F' = 'Female' ' ' = 'Not entered' other = 'Miscoded'")
AGE = value_format("age", "low-29 = 'Less than 30' 30-50 = '30 to 50' 51-high = '51+'")
LIKERT = value_format(
    "$likert",
    """'1' = 'Strongly disagree' '2' = 'Disagree' '3' = 'No opinion'
                                    '4' = 'Agree' '5' = 'Strongly agree'""",
)
DX = value_format(
    "$dx",
    """1 = 'Routine Visit' 2 = 'Cold' 3 = 'Heart Problems' 4 = 'GI Problems'
                            5 = 'Psychiatric' 6 = 'Injury' 7 = 'Infection'""",
)
YESNO = value_format("$yesno", "'Y','1' = 'Yes' 'N','0' = 'No' ' ' = 'Not Given'")
SIZE = value_format("$size", "'S' = 'Small' 'M' = 'Medium' 'L' = 'Large' ' ' = 'Missing'")
GENDER = value_format("$gender", "'F' = 'Female' 'M' = 'Male' ' ' = 'Not Given'")
GROUPFMT = value_format("groupfmt", "0 = 'A' 1 = 'B' 2 = 'C'")
TWO = value_format("two", "low-3 = 'Group 1' 4-5 = 'Group 2' . = 'Missing' other = 'Other values'")

# Formats permanently attached to variables of the LEARN tables (FORMAT statements).
TABLE_FORMATS = {
    "survey": {
        "Gender": GENDER_SURVEY,
        "Age": AGE,
        **{f"Ques{i}": LIKERT for i in range(1, 6)},
        "Salary": "dollar10.0",
    },
    "clinic": {"Dx": DX, "VisitDate": "mmddyy10."},
    "college": {"Gender": GENDER, "SchoolSize": SIZE, "Scholarship": YESNO},
    "assign": {"Group": GROUPFMT},
    "bicycles": {"UnitCost": "dollar10.", "TotalSales": "dollar10."},
    "inventory": {"Price": "dollar8.2"},
    "newproducts": {"Price": "dollar8.2"},
    "stocks": {"Date": "mmddyy10.", "Price": "dollar8."},
    "right": {"Salary": "dollar10."},
    "gym": {"Date": "mmddyy8.", "Fee": "dollar6."},
    "hosp": {"AdmitDate": "mmddyy10.", "DOB": "mmddyy10.", "DischrDate": "mmddyy10."},
    "hosp_discharge": {"Discharge": "date9."},
}

LABELS = {
    "medical": {"VisitDate": "Visit Date", "HR": "Heart Rate"},
    "bicycles": {"TotalSales": "Sales in Thousands", "Manuf": "Manufacturer"},
    "survey": {
        "ID": "Subject ID",
        "Gender": "Gender",
        "Age": "Age as of 1/1/2006",
        "Salary": "Yearly Salary",
        "Ques1": "The governor doing a good job?",
        "Ques2": "The property tax should be lowered",
        "Ques3": "Guns should be banned",
        "Ques4": "Expand the Green Acre program",
        "Ques5": "The school needs to be expanded",
    },
    "test_scores": {"ID": "Student ID", "Score1": "Math Score", "Score2": "Science Score", "Score3": "English Score"},
    "personal": {"SS": "Social Security Number", "AcctNum": "Account Number", "DOB": "Date of Birth"},
    "blood": {"Gender": "Gender", "BloodType": "Blood Type", "AgeGroup": "Age Group", "Chol": "Cholesterol"},
    "assign": {"Group": "Group"},
}
