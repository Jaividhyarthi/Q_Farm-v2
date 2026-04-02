"""
Crop Journey Tracker — SQLite-based daily farming journal.
"""
import sqlite3
import json
from datetime import datetime

DB_PATH = "qfarm_journeys.db"

CROP_STAGES = {
    "Rice": [
        {"day_range": (0,7), "stage": "Seed Preparation", "advice": "Soak seeds 24hrs, treat with fungicide. Prepare nursery bed."},
        {"day_range": (8,25), "stage": "Nursery", "advice": "Keep nursery flooded 2-3cm. Monitor for leaf blast."},
        {"day_range": (26,35), "stage": "Transplanting", "advice": "Transplant 2-3 seedlings per hill at 20x15cm spacing."},
        {"day_range": (36,65), "stage": "Vegetative Growth", "advice": "Maintain 5cm water. Apply urea top dressing at 30 days."},
        {"day_range": (66,95), "stage": "Reproductive", "advice": "Critical water stage. Do not drain. Watch for stem borer."},
        {"day_range": (96,125), "stage": "Ripening", "advice": "Drain field 10 days before harvest. Monitor grain moisture."},
        {"day_range": (126,999), "stage": "Harvest Ready", "advice": "Harvest when 80% grains golden. Moisture 20-22%."},
    ],
    "Wheat": [
        {"day_range": (0,5), "stage": "Sowing", "advice": "Sow at 5cm depth, 22.5cm row spacing. Apply basal DAP."},
        {"day_range": (6,20), "stage": "Germination", "advice": "First irrigation 21 days after sowing."},
        {"day_range": (21,45), "stage": "Tillering", "advice": "Apply urea top dressing. Second irrigation at 40 days."},
        {"day_range": (46,70), "stage": "Jointing", "advice": "Third irrigation. Monitor for rust disease."},
        {"day_range": (71,95), "stage": "Heading", "advice": "Critical water stage. Avoid moisture stress."},
        {"day_range": (96,115), "stage": "Grain Filling", "advice": "Last irrigation. Monitor for aphids."},
        {"day_range": (116,999), "stage": "Harvest Ready", "advice": "Harvest when golden. Grain moisture 12-14%."},
    ],
    "Tomato": [
        {"day_range": (0,7), "stage": "Germination", "advice": "Start in seed trays. Keep moist, 25-30C."},
        {"day_range": (8,25), "stage": "Seedling", "advice": "Harden seedlings before transplant."},
        {"day_range": (26,35), "stage": "Transplanting", "advice": "Transplant at 60x45cm. Apply basal NPK."},
        {"day_range": (36,55), "stage": "Vegetative", "advice": "Stake plants. Prune suckers. Apply nitrogen."},
        {"day_range": (56,75), "stage": "Flowering", "advice": "Reduce N, increase P. Ensure pollination."},
        {"day_range": (76,95), "stage": "Fruiting", "advice": "Increase K. Watch for blossom end rot."},
        {"day_range": (96,999), "stage": "Harvest", "advice": "Pick when fruits show color break."},
    ],
}

DEFAULT_STAGES = [
    {"day_range": (0,10), "stage": "Planting", "advice": "Prepare soil, plant at recommended spacing."},
    {"day_range": (11,30), "stage": "Establishment", "advice": "Monitor moisture. Protect from pests."},
    {"day_range": (31,60), "stage": "Vegetative Growth", "advice": "Apply fertilizers. Ensure irrigation."},
    {"day_range": (61,90), "stage": "Flowering/Fruiting", "advice": "Maintain consistent water and nutrients."},
    {"day_range": (91,120), "stage": "Maturation", "advice": "Reduce irrigation. Monitor harvest readiness."},
    {"day_range": (121,999), "stage": "Harvest", "advice": "Harvest at optimal maturity."},
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS journeys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            crop TEXT NOT NULL,
            location_name TEXT,
            latitude REAL, longitude REAL,
            start_date TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            soil_type TEXT,
            initial_analysis TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS journal_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            journey_id INTEGER NOT NULL,
            day_number INTEGER NOT NULL,
            image_path TEXT, notes TEXT,
            weather_data TEXT, soil_analysis TEXT,
            advisory TEXT, stage TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (journey_id) REFERENCES journeys(id)
        );
    """)
    conn.commit()
    conn.close()

def create_journey(user_id, crop, location_name, lat, lon, soil_type, initial_analysis):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO journeys (user_id,crop,location_name,latitude,longitude,start_date,soil_type,initial_analysis) VALUES (?,?,?,?,?,?,?,?)",
        (user_id, crop, location_name, lat, lon, datetime.now().strftime("%Y-%m-%d"),
         soil_type, json.dumps(initial_analysis) if isinstance(initial_analysis, dict) else str(initial_analysis))
    )
    jid = cur.lastrowid
    conn.commit(); conn.close()
    return jid

def get_user_journeys(user_id):
    conn = get_db()
    rows = conn.execute("SELECT * FROM journeys WHERE user_id=? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        start = datetime.strptime(d["start_date"], "%Y-%m-%d")
        d["day_number"] = (datetime.now() - start).days + 1
        d["stage"] = get_crop_stage(d["crop"], d["day_number"])
        result.append(d)
    return result

def get_journey(journey_id):
    conn = get_db()
    j = conn.execute("SELECT * FROM journeys WHERE id=?", (journey_id,)).fetchone()
    if not j:
        conn.close(); return None
    entries = conn.execute("SELECT * FROM journal_entries WHERE journey_id=? ORDER BY day_number DESC", (journey_id,)).fetchall()
    conn.close()
    d = dict(j)
    start = datetime.strptime(d["start_date"], "%Y-%m-%d")
    d["day_number"] = (datetime.now() - start).days + 1
    d["stage_info"] = get_crop_stage(d["crop"], d["day_number"])
    d["entries"] = [dict(e) for e in entries]
    if d.get("initial_analysis"):
        try: d["initial_analysis"] = json.loads(d["initial_analysis"])
        except: pass
    for entry in d["entries"]:
        for f in ["weather_data", "soil_analysis", "advisory"]:
            if entry.get(f):
                try: entry[f] = json.loads(entry[f])
                except: pass
    return d

def add_journal_entry(journey_id, day_number, image_path=None, notes="",
                      weather_data=None, soil_analysis=None, advisory=None, stage=""):
    conn = get_db()
    conn.execute(
        "INSERT INTO journal_entries (journey_id,day_number,image_path,notes,weather_data,soil_analysis,advisory,stage) VALUES (?,?,?,?,?,?,?,?)",
        (journey_id, day_number, image_path, notes,
         json.dumps(weather_data) if weather_data else None,
         json.dumps(soil_analysis) if soil_analysis else None,
         json.dumps(advisory) if advisory else None, stage)
    )
    conn.commit(); conn.close()

def complete_journey(journey_id):
    conn = get_db()
    conn.execute("UPDATE journeys SET status='completed' WHERE id=?", (journey_id,))
    conn.commit(); conn.close()

def get_crop_stage(crop, day_number):
    stages = CROP_STAGES.get(crop, DEFAULT_STAGES)
    for s in stages:
        if s["day_range"][0] <= day_number <= s["day_range"][1]:
            return {"stage": s["stage"], "advice": s["advice"], "day": day_number}
    return {"stage": "Unknown", "advice": "Continue monitoring.", "day": day_number}

init_db()
