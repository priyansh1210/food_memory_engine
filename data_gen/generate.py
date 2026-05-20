"""
Synthetic HR data generator.

Produces realistically-correlated data:
- employees with department / role / level
- attendance with overtime patterns
- performance reviews (1-5 ratings)
- engagement surveys (with free-text comments)
- exit interviews (with reasons + free-text)
- hiring pipeline funnel
Signals for attrition/burnout are intentionally baked in so downstream ML/NLP can
actually find them.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker
from sqlalchemy import text

from common.config import N_EMPLOYEES, RAW_SCHEMA, SEED, get_engine

fake = Faker()
Faker.seed(SEED)
random.seed(SEED)
np.random.seed(SEED)

DEPARTMENTS = [
    "Engineering",
    "Product",
    "Design",
    "Data",
    "Marketing",
    "Sales",
    "Customer Support",
    "Operations",
    "Finance",
    "HR",
]
LEVELS = ["IC1", "IC2", "IC3", "IC4", "IC5", "M1", "M2", "M3"]
LOCATIONS = ["Bengaluru", "Hyderabad", "Mumbai", "Gurgaon", "Pune", "Remote"]
SOURCES = ["Referral", "LinkedIn", "Career Site", "Recruiter", "Campus"]
PIPELINE_STAGES = ["Applied", "Screen", "Interview", "Offer", "Hired", "Rejected"]
EXIT_REASONS = [
    "Better opportunity",
    "Compensation",
    "Manager issues",
    "Burnout",
    "Career growth",
    "Relocation",
    "Work-life balance",
    "Toxic team culture",
    "Personal reasons",
]

POSITIVE_COMMENTS = [
    "Great team and supportive manager. I feel valued and learn a lot every day.",
    "Love the autonomy and the impact my work has. Excellent peers.",
    "Strong engineering culture, fair reviews, and good growth opportunities.",
    "Manager actively supports my career development. I feel heard.",
    "Compensation is competitive and the benefits are excellent.",
    "Cross-functional collaboration is smooth and respectful here.",
]
NEUTRAL_COMMENTS = [
    "Work is fine but the roadmap changes too often.",
    "Decent team but processes could be improved.",
    "Comp is okay. Promotion process is unclear.",
    "Some meetings feel unnecessary. Otherwise OK.",
    "Good people, but lately we've been stretched thin.",
]
NEGATIVE_COMMENTS = [
    "I am completely burned out. Constant overtime and no recognition.",
    "My manager micromanages everything and shuts down ideas. It's exhausting.",
    "The team culture has become toxic. Politics over performance.",
    "Promotion process is opaque and unfair. Senior leadership doesn't listen.",
    "Workload is unsustainable. Lost three teammates this quarter and no backfills.",
    "Pay is below market and reviews feel arbitrary. Looking elsewhere.",
    "I dread Mondays. The constant fire drills are killing morale.",
    "Leadership keeps shipping unrealistic deadlines. We are heading for a wall.",
]

EXIT_COMMENTS_BY_REASON = {
    "Burnout": [
        "Worked 60+ hours every week for the last six months. Health is shot.",
        "No matter how much I delivered, the goalposts kept moving.",
        "Constant on-call without rotation. Couldn't take a real vacation.",
    ],
    "Manager issues": [
        "Manager played favorites and gave me low ratings despite strong delivery.",
        "Lack of trust and constant micromanagement made the role unbearable.",
        "My manager took credit for my work and never advocated for me.",
    ],
    "Toxic team culture": [
        "Backchanneling and politics ran the team. No psychological safety.",
        "Senior folks shut down dissent. Innovation died quickly.",
        "Bullying behavior went unaddressed by leadership.",
    ],
    "Compensation": [
        "Got an offer with 40% bump elsewhere. We hadn't even had a comp conversation.",
        "Below-market pay for the work expected.",
    ],
    "Career growth": [
        "Promotion was promised twice and never happened.",
        "No clear path forward in this org.",
    ],
    "Better opportunity": [
        "Joining a more ambitious team in a higher-growth space.",
        "Found a role with better scope and ownership.",
    ],
    "Work-life balance": [
        "Couldn't sustain the pace alongside family commitments.",
        "Hours were unpredictable and weekends rarely felt off.",
    ],
    "Relocation": ["Moving cities for family reasons."],
    "Personal reasons": ["Taking a break for personal reasons."],
}


@dataclass
class GenConfig:
    n_employees: int = N_EMPLOYEES
    attrition_rate: float = 0.18
    n_candidates: int = 800
    months_of_history: int = 12


# ---------- Helpers ----------------------------------------------------------

def _comment_for_engagement(score: int) -> str:
    if score >= 8:
        return random.choice(POSITIVE_COMMENTS)
    if score >= 5:
        return random.choice(NEUTRAL_COMMENTS)
    return random.choice(NEGATIVE_COMMENTS)


def _random_dept_level(rng: random.Random) -> tuple[str, str, str]:
    dept = rng.choice(DEPARTMENTS)
    level = rng.choices(LEVELS, weights=[15, 25, 25, 15, 7, 7, 4, 2])[0]
    role_map = {
        "Engineering": "Software Engineer",
        "Product": "Product Manager",
        "Design": "Product Designer",
        "Data": "Data Scientist",
        "Marketing": "Marketing Lead",
        "Sales": "Account Executive",
        "Customer Support": "Support Specialist",
        "Operations": "Ops Analyst",
        "Finance": "Financial Analyst",
        "HR": "HR Business Partner",
    }
    role = role_map[dept]
    if level.startswith("M"):
        role = role.replace("Specialist", "Manager").replace("Analyst", "Manager")
        if "Manager" not in role:
            role += " Manager"
    return dept, level, role


def _level_to_salary(level: str, rng: random.Random) -> int:
    base = {
        "IC1": 700_000,
        "IC2": 1_100_000,
        "IC3": 1_700_000,
        "IC4": 2_500_000,
        "IC5": 3_500_000,
        "M1": 2_300_000,
        "M2": 3_400_000,
        "M3": 5_000_000,
    }[level]
    return int(base * rng.uniform(0.85, 1.2))


# ---------- Generators -------------------------------------------------------

def gen_employees(cfg: GenConfig) -> pd.DataFrame:
    rng = random.Random(SEED)
    today = date.today()
    rows: list[dict] = []
    for i in range(1, cfg.n_employees + 1):
        dept, level, role = _random_dept_level(rng)
        hire_date = fake.date_between(start_date="-6y", end_date="-30d")
        gender = rng.choice(["Female", "Male", "Non-binary"])
        first = fake.first_name_female() if gender == "Female" else fake.first_name_male()
        last = fake.last_name()
        rows.append({
            "employee_id": i,
            "full_name": f"{first} {last}",
            "email": f"{first.lower()}.{last.lower()}{i}@acme.test",
            "gender": gender,
            "age": rng.randint(22, 58),
            "department": dept,
            "role": role,
            "level": level,
            "location": rng.choice(LOCATIONS),
            "hire_date": hire_date,
            "manager_id": None,
            "salary_inr": _level_to_salary(level, rng),
            "is_active": True,
            "exit_date": None,
        })
    df = pd.DataFrame(rows)

    # Assign managers within department, preferring higher-level ICs/Ms
    for dept in DEPARTMENTS:
        dept_emps = df[df.department == dept]
        managers = dept_emps[dept_emps.level.str.startswith("M")].employee_id.tolist()
        if not managers:
            managers = dept_emps.sort_values("level", ascending=False).head(2).employee_id.tolist()
        for idx in dept_emps.index:
            if df.at[idx, "level"].startswith("M3"):
                continue
            mgr = random.choice(managers)
            if mgr != df.at[idx, "employee_id"]:
                df.at[idx, "manager_id"] = mgr

    # Coerce manager_id to nullable int (so to_sql writes INTEGER, not float/text)
    df["manager_id"] = df["manager_id"].astype("Int64")

    # Attrition: bias toward employees with negative-engagement traits later
    n_exit = int(cfg.n_employees * cfg.attrition_rate)
    exit_idx = df.sample(n=n_exit, random_state=SEED).index
    for idx in exit_idx:
        hire = df.at[idx, "hire_date"]
        # exited sometime between hire+90d and today
        earliest = hire + timedelta(days=90)
        if earliest >= today:
            continue
        df.at[idx, "is_active"] = False
        df.at[idx, "exit_date"] = fake.date_between(start_date=earliest, end_date=today)
    return df


def gen_attendance(employees: pd.DataFrame, cfg: GenConfig) -> pd.DataFrame:
    today = date.today()
    start = today - timedelta(days=cfg.months_of_history * 30)
    rows: list[dict] = []
    for _, emp in employees.iterrows():
        # Per-employee chronic-overtime tendency (0..1)
        overtime_bias = np.clip(np.random.beta(2, 5), 0, 1)
        # If exited, restrict range
        emp_start = max(start, emp["hire_date"])
        emp_end = today if emp["is_active"] else emp["exit_date"]
        if emp_end is None or emp_end <= emp_start:
            continue
        days = pd.date_range(emp_start, emp_end, freq="B")  # business days
        for d in days:
            # 5% leave probability
            if random.random() < 0.05:
                rows.append({
                    "employee_id": int(emp["employee_id"]),
                    "work_date": d.date(),
                    "hours_worked": 0.0,
                    "overtime_hours": 0.0,
                    "leave_type": random.choice(["sick", "casual", "earned", "personal"]),
                })
                continue
            base_hours = np.random.normal(8.0, 0.6)
            overtime = max(0.0, np.random.normal(overtime_bias * 3.5, 1.0))
            rows.append({
                "employee_id": int(emp["employee_id"]),
                "work_date": d.date(),
                "hours_worked": round(float(base_hours + overtime), 2),
                "overtime_hours": round(float(overtime), 2),
                "leave_type": None,
            })
    return pd.DataFrame(rows)


def gen_performance_reviews(employees: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    for _, emp in employees.iterrows():
        # 1-3 reviews per employee depending on tenure
        tenure_years = max(1, (date.today() - emp["hire_date"]).days // 365)
        n_reviews = min(3, max(1, tenure_years))
        # Base rating: managers tend higher, exits tend lower
        base = 3.4
        if emp["level"].startswith("M"):
            base += 0.3
        if not emp["is_active"]:
            base -= 0.6
        for k in range(n_reviews):
            review_date = fake.date_between(start_date="-3y", end_date="-30d")
            rating = int(np.clip(round(np.random.normal(base, 0.7)), 1, 5))
            mgr = emp["manager_id"]
            rows.append({
                "employee_id": int(emp["employee_id"]),
                "review_date": review_date,
                "rating": rating,
                "reviewer_id": int(mgr) if pd.notna(mgr) else None,
                "promotion_recommended": rating == 5 and random.random() < 0.6,
                "comments": _review_comment(rating),
            })
    return pd.DataFrame(rows)


def _review_comment(rating: int) -> str:
    if rating == 5:
        return "Consistently exceeds expectations. Strong technical and leadership signal."
    if rating == 4:
        return "Solid performer. Owns scope independently and mentors peers."
    if rating == 3:
        return "Meets expectations. Some scope for growth in cross-team influence."
    if rating == 2:
        return "Below expectations. Quality and delivery need improvement."
    return "Significantly below expectations. Performance plan required."


def gen_surveys(employees: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    today = date.today()
    for _, emp in employees.iterrows():
        # Latent satisfaction with bias for exited
        latent = np.random.normal(6.5 if emp["is_active"] else 4.2, 1.8)
        # 2 surveys per employee in last 12 months
        for k in range(2):
            d = today - timedelta(days=30 + k * 150 + random.randint(-15, 15))
            if d < emp["hire_date"]:
                continue
            if emp["exit_date"] and d > emp["exit_date"]:
                continue
            engagement = int(np.clip(round(latent + np.random.normal(0, 1.0)), 1, 10))
            satisfaction = int(np.clip(round(latent + np.random.normal(0, 1.0)), 1, 10))
            nps = int(np.clip(round((engagement - 5) * 2 + np.random.normal(0, 1)), -10, 10))
            rows.append({
                "employee_id": int(emp["employee_id"]),
                "survey_date": d,
                "engagement_score": engagement,
                "satisfaction_score": satisfaction,
                "nps": nps,
                "comment": _comment_for_engagement(engagement),
            })
    return pd.DataFrame(rows)


def gen_exit_interviews(employees: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    exited = employees[~employees["is_active"]]
    for _, emp in exited.iterrows():
        reason = random.choice(EXIT_REASONS)
        comment_pool = EXIT_COMMENTS_BY_REASON.get(reason, ["No additional comment."])
        rows.append({
            "employee_id": int(emp["employee_id"]),
            "exit_date": emp["exit_date"],
            "primary_reason": reason,
            "would_recommend": random.random() < 0.45,
            "comment": random.choice(comment_pool),
        })
    return pd.DataFrame(rows)


def gen_hiring_pipeline(cfg: GenConfig) -> pd.DataFrame:
    rows: list[dict] = []
    today = date.today()
    for cand_id in range(1, cfg.n_candidates + 1):
        dept = random.choice(DEPARTMENTS)
        role_map = {
            "Engineering": "Software Engineer",
            "Product": "Product Manager",
            "Design": "Product Designer",
            "Data": "Data Scientist",
            "Marketing": "Marketing Lead",
            "Sales": "Account Executive",
            "Customer Support": "Support Specialist",
            "Operations": "Ops Analyst",
            "Finance": "Financial Analyst",
            "HR": "HR Business Partner",
        }
        role = role_map[dept]
        applied = fake.date_between(
            start_date=today - timedelta(days=270),
            end_date=today - timedelta(days=7),
        )
        # Funnel
        # Applied -> Screen (60%) -> Interview (50%) -> Offer (40%) -> Hired (60%)
        stage = "Applied"
        decision = None
        if random.random() < 0.6:
            stage = "Screen"
            if random.random() < 0.5:
                stage = "Interview"
                if random.random() < 0.4:
                    stage = "Offer"
                    if random.random() < 0.6:
                        stage = "Hired"
                        decision = "accepted"
                    else:
                        stage = "Rejected"
                        decision = "candidate_declined"
                else:
                    stage = "Rejected"
                    decision = "interview_failed"
            else:
                stage = "Rejected"
                decision = "screen_failed"
        else:
            stage = "Rejected"
            decision = "application_filtered"
        decision_date = None
        if stage != "Applied":
            offset = random.randint(2, 45)
            decision_date = applied + timedelta(days=offset)
            if decision_date > today:
                decision_date = today
        rows.append({
            "candidate_id": cand_id,
            "candidate_name": fake.name(),
            "department": dept,
            "role": role,
            "source": random.choice(SOURCES),
            "application_date": applied,
            "stage": stage,
            "decision": decision,
            "decision_date": decision_date,
        })
    return pd.DataFrame(rows)


# ---------- Load to Postgres -------------------------------------------------

DDL = f"""
CREATE SCHEMA IF NOT EXISTS {RAW_SCHEMA};

DROP TABLE IF EXISTS {RAW_SCHEMA}.employees CASCADE;
DROP TABLE IF EXISTS {RAW_SCHEMA}.attendance CASCADE;
DROP TABLE IF EXISTS {RAW_SCHEMA}.performance_reviews CASCADE;
DROP TABLE IF EXISTS {RAW_SCHEMA}.surveys CASCADE;
DROP TABLE IF EXISTS {RAW_SCHEMA}.exit_interviews CASCADE;
DROP TABLE IF EXISTS {RAW_SCHEMA}.hiring_pipeline CASCADE;
"""


def load_to_postgres(tables: dict[str, pd.DataFrame]) -> None:
    engine = get_engine()
    with engine.begin() as conn:
        for stmt in DDL.strip().split(";\n"):
            s = stmt.strip()
            if s:
                conn.execute(text(s))
    for name, df in tables.items():
        print(f"  -> writing {RAW_SCHEMA}.{name}: {len(df):,} rows")
        df.to_sql(name, engine, schema=RAW_SCHEMA, if_exists="replace", index=False, method="multi", chunksize=2000)


def main() -> None:
    cfg = GenConfig()
    print(f"Generating data for {cfg.n_employees} employees (seed={SEED})")
    employees = gen_employees(cfg)
    print(f"  employees: {len(employees)} (active={employees.is_active.sum()})")
    attendance = gen_attendance(employees, cfg)
    print(f"  attendance: {len(attendance):,} rows")
    reviews = gen_performance_reviews(employees)
    print(f"  performance_reviews: {len(reviews)}")
    surveys = gen_surveys(employees)
    print(f"  surveys: {len(surveys)}")
    exits = gen_exit_interviews(employees)
    print(f"  exit_interviews: {len(exits)}")
    hiring = gen_hiring_pipeline(cfg)
    print(f"  hiring_pipeline: {len(hiring)}")

    load_to_postgres({
        "employees": employees,
        "attendance": attendance,
        "performance_reviews": reviews,
        "surveys": surveys,
        "exit_interviews": exits,
        "hiring_pipeline": hiring,
    })
    print("Done.")


if __name__ == "__main__":
    main()
