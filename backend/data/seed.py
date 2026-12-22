import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "sales.db"

REGIONS = ["North America", "Europe", "APAC", "LATAM"]
REPS = {
    "North America": ["Ava Patel", "Liam Chen", "Noah Brooks"],
    "Europe": ["Emma Schulz", "Lucas Moreau"],
    "APAC": ["Priya Raman", "Kenji Sato"],
    "LATAM": ["Sofia Alvarez", "Mateo Silva"],
}
INDUSTRIES = ["Healthcare", "Finance", "Retail", "Education", "Manufacturing", "Government"]
PRODUCTS = ["Email Protection", "Threat Intelligence", "Data Loss Prevention", "Security Awareness"]
STAGES = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]


def build(db_path=DB_PATH, seed=7):
    rng = random.Random(seed)
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.executescript("""
        CREATE TABLE reps (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
        CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT, industry TEXT, region TEXT);
        CREATE TABLE deals (
            id INTEGER PRIMARY KEY,
            account_id INTEGER REFERENCES accounts(id),
            rep_id INTEGER REFERENCES reps(id),
            product TEXT,
            stage TEXT,
            amount REAL,
            created_date TEXT,
            close_date TEXT
        );
    """)

    rep_ids = {}
    for region, names in REPS.items():
        for name in names:
            cur.execute("INSERT INTO reps (name, region) VALUES (?, ?)", (name, region))
            rep_ids.setdefault(region, []).append(cur.lastrowid)

    prefixes = ["Blue", "Summit", "Nova", "Apex", "Harbor", "Pioneer", "Vertex", "Cedar", "Orion", "Atlas"]
    suffixes = ["Health", "Bank", "Retail", "Labs", "Systems", "Group", "Partners", "University", "Logistics", "Energy"]
    account_ids = []
    for i in range(40):
        name = f"{prefixes[i % 10]} {suffixes[(i * 3) % 10]}"
        if i >= 10:
            name += f" {['Co', 'Inc', 'Ltd'][i % 3]}"
        region = REGIONS[i % 4]
        cur.execute("INSERT INTO accounts (name, industry, region) VALUES (?, ?, ?)",
                    (name, INDUSTRIES[i % len(INDUSTRIES)], region))
        account_ids.append((cur.lastrowid, region))

    start = date(2026, 1, 5)
    for _ in range(220):
        account_id, region = rng.choice(account_ids)
        created = start + timedelta(days=rng.randint(0, 330))
        stage = rng.choices(STAGES, weights=[10, 12, 14, 10, 30, 24])[0]
        close = created + timedelta(days=rng.randint(20, 120))
        amount = round(rng.choice([8, 12, 18, 25, 40, 60, 85, 120]) * 1000 * rng.uniform(0.8, 1.3), -2)
        cur.execute(
            "INSERT INTO deals (account_id, rep_id, product, stage, amount, created_date, close_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, rng.choice(rep_ids[region]), rng.choice(PRODUCTS), stage, amount,
             created.isoformat(), close.isoformat()),
        )
    con.commit()
    con.close()
    return db_path


if __name__ == "__main__":
    print(f"Created {build()}")
