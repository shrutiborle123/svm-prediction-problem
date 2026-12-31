import math
import pickle
from pathlib import Path

import pandas as pd
from flask import Flask, render_template_string, request

app = Flask(__name__)

with open(Path(__file__).with_name("svc.pkl"), "rb") as f:
    model = pickle.load(f)

# name, label, options as (text shown, value sent to the model).
# These codes must match the encoding used when the model was trained.
YES_NO = [("No", 0), ("Yes", 1)]
CHOICES = [
    ("Gender", "Gender", [("Male", 1), ("Female", 0)]),
    ("Married", "Married", YES_NO),
    ("Dependents", "Dependents", [("0", 0), ("1", 1), ("2", 2), ("3 or more", 3)]),
    ("Education", "Education", [("Graduate", 0), ("Not graduate", 1)]),
    ("Self_Employed", "Self-employed", YES_NO),
    ("Credit_History", "Has a good credit history", [("Yes", 1), ("No", 0)]),
    ("Property_Area", "Property area", [("Urban", 2), ("Semiurban", 1), ("Rural", 0)]),
]
# name, label, default, minimum, maximum
NUMBERS = [
    ("ApplicantIncome", "Your monthly income", 5000, 0, 100000),
    ("CoapplicantIncome", "Co-applicant monthly income", 0, 0, 100000),
    ("LoanAmount", "Loan amount (in thousands)", 128, 1, 1000),
    ("Loan_Amount_Term", "Loan term (months)", 360, 12, 480),
]

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nivaas: home loan eligibility check</title>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=Figtree:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--ink:#0e3b39;--paper:#f3f8f6;--mint:#cfe8df;--sun:#f4b63f;--white:#fff;--red:#a63a2b}
*{box-sizing:border-box;margin:0}
html{scroll-behavior:smooth}
body{font:17px/1.6 Figtree,sans-serif;background:var(--paper);color:var(--ink)}
h1,h2,h3,.logo{font-family:'Bricolage Grotesque',sans-serif;line-height:1.1}
.wrap{max-width:1080px;margin:auto;padding:0 22px}
header{background:var(--ink);color:var(--white)}
nav{display:flex;justify-content:space-between;align-items:center;padding:20px 0}
.logo{font-size:1.5rem;font-weight:800}
nav a{color:var(--white)}
.hero,.split{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;align-items:center}
.hero{padding-top:30px;padding-bottom:60px}
h1{font-size:clamp(2.3rem,6vw,4rem);margin-bottom:18px}
h2{font-size:2rem;margin-bottom:14px}
svg{width:100%;height:auto}
.btn{display:inline-block;background:var(--sun);color:var(--ink);border:0;border-radius:8px;padding:14px 26px;font:600 1rem Figtree,sans-serif;text-decoration:none;cursor:pointer;margin-top:22px}
section{padding:60px 0}
form{background:var(--white);border:1px solid var(--mint);border-radius:18px;padding:30px}
.fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:18px}
label{display:block;font-weight:600;font-size:.95rem}
input,select{width:100%;margin-top:6px;padding:12px;border:1px solid #9bbdb2;border-radius:8px;font:inherit;background:var(--white);color:var(--ink)}
:focus-visible{outline:3px solid var(--sun);outline-offset:2px}
.result{border-radius:14px;padding:24px;margin-bottom:24px;background:var(--mint)}
.result.no,.result.err{background:#fbe3df;color:var(--red)}
.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:28px}
.steps div{border-top:4px solid var(--sun);padding-top:14px}
footer{background:var(--ink);color:var(--mint);padding:28px 0;font-size:.9rem}
@media(max-width:760px){.hero,.split{grid-template-columns:1fr}form{padding:20px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>
</head>
<body>
<header>
  <nav class="wrap"><span class="logo">Nivaas</span><a href="#check">Check eligibility</a></nav>
  <div class="wrap hero">
    <div>
      <h1>Find out where your home loan stands</h1>
      <p>Answer eleven questions and get an instant estimate from our machine learning model.</p>
      <a class="btn" href="#check">Start your check</a>
    </div>
    <svg viewBox="0 0 400 320" role="img" aria-label="Illustration of a house at sunrise">
      <circle cx="290" cy="90" r="62" fill="#f4b63f"/>
      <path d="M60 160 180 60l120 100v130H60z" fill="#cfe8df"/>
      <path d="M40 170 180 50l140 120" fill="none" stroke="#fff" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M150 290v-80h60v80z" fill="#0e3b39"/>
      <path d="M85 185h45v40H85zm145 0h45v40h-45z" fill="#f4b63f"/>
      <circle cx="345" cy="235" r="35" fill="#5fa58e"/><path d="M345 250v40M20 292h360" stroke="#fff" stroke-width="8"/>
    </svg>
  </div>
</header>
<main class="wrap">
  <section id="check">
    <h2>Your details</h2>
    {% if error %}<div class="result err" role="alert">{{ error }}</div>{% endif %}
    {% if result %}
    <div class="result {{ 'no' if result == 'N' }}" role="status">
      <h3>{{ 'Likely to be approved' if result == 'Y' else 'Unlikely to be approved' }}</h3>
      <p>This is a model estimate, not a lender's decision.</p>
    </div>
    {% endif %}
    <form method="post" action="/#check">
      <div class="fields">
      {% for name, label, options in choices %}
        <label>{{ label }}<select name="{{ name }}">
        {% for text, value in options %}<option value="{{ value }}" {{ 'selected' if form.get(name) == value|string }}>{{ text }}</option>{% endfor %}
        </select></label>
      {% endfor %}
      {% for name, label, default, low, high in numbers %}
        <label>{{ label }}<input type="number" step="any" name="{{ name }}" min="{{ low }}" max="{{ high }}" value="{{ form.get(name, default) }}" required></label>
      {% endfor %}
      </div>
      <button class="btn">Check eligibility</button>
    </form>
  </section>
  <section class="split">
    <div>
      <h2>Before you apply</h2>
      <p>Lenders verify more than a form can capture. Keeping these ready makes the real application quicker.</p>
    </div>
    <svg viewBox="0 0 320 220" role="img" aria-label="Illustration of documents and a tick">
      <rect x="55" y="25" width="140" height="180" rx="10" fill="#cfe8df" transform="rotate(-7 125 115)"/>
      <rect x="90" y="20" width="140" height="180" rx="10" fill="#fff" stroke="#0e3b39" stroke-width="4"/>
      <path d="M112 60h96M112 90h96M112 120h60" stroke="#5fa58e" stroke-width="8" stroke-linecap="round"/>
      <circle cx="232" cy="165" r="36" fill="#f4b63f"/><path d="m215 166 12 12 23-26" fill="none" stroke="#0e3b39" stroke-width="8"/>
    </svg>
  </section>
  <section class="steps">
    <div><h3>Identity and address</h3><p>Government-issued ID and recent proof of where you live.</p></div>
    <div><h3>Income</h3><p>Salary slips or tax returns, plus bank statements.</p></div>
    <div><h3>Property</h3><p>The sale agreement, title papers and approved plan.</p></div>
  </section>
</main>
<footer><div class="wrap">Nivaas is a demonstration project. Results are estimates and are not financial advice.</div></footer>
</body>
</html>"""


@app.route("/", methods=["GET", "POST"])
def home():
    result = error = None
    if request.method == "POST":
        try:
            row = {}
            for name, _, options in CHOICES:
                value = int(request.form[name])
                if value not in [v for _, v in options]:
                    raise ValueError
                row[name] = value
            for name, _, _, low, high in NUMBERS:
                value = float(request.form[name])
                if not math.isfinite(value) or not low <= value <= high:
                    raise ValueError
                row[name] = value
            data = pd.DataFrame([row])[list(model.feature_names_in_)]
            result = model.predict(data)[0]
        except (KeyError, ValueError):
            error = "Check your entries. Every field needs a value within its allowed range."
    return render_template_string(PAGE, result=result, error=error, form=request.form,
                                  choices=CHOICES, numbers=NUMBERS)


if __name__ == "__main__":
    app.run()