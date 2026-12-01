from datetime import datetime, date, timedelta
from pathlib import Path
import csv
import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException, Query

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "traffic_parking_sample.csv"
DB_FILE = BASE_DIR / "smartflow.db"

app = FastAPI(
    title="SmartFlow Admin Dashboard API",
    description="Melvin's Module 6 backend: road monitoring, parking occupancy, filters, and reports.",
    version="1.0.0",
)

def get_connection():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    """Create the observations table and load the sample CSV once."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                location TEXT NOT NULL,
                road_id TEXT NOT NULL,
                road_name TEXT NOT NULL,
                parking_id TEXT NOT NULL,
                parking_name TEXT NOT NULL,
                vehicle_count INTEGER NOT NULL,
                parking_total INTEGER NOT NULL,
                parking_occupied INTEGER NOT NULL
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
        if count == 0 and DATA_FILE.exists():
            with DATA_FILE.open("r", newline="", encoding="utf-8") as file:
                reader = csv.DictReader(file)
                conn.executemany("""
                    INSERT INTO observations
                    (timestamp, location, road_id, road_name, parking_id,
                     parking_name, vehicle_count, parking_total, parking_occupied)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    (
                        row["timestamp"], row["location"], row["road_id"],
                        row["road_name"], row["parking_id"], row["parking_name"],
                        int(row["vehicle_count"]), int(row["parking_total"]),
                        int(row["parking_occupied"])
                    )
                    for row in reader
                ])

@app.on_event("startup")
def startup_event():
    initialize_database()

def build_filters(location: Optional[str], start_time: Optional[str], end_time: Optional[str]):
    clauses = []
    values = []
    if location:
        clauses.append("location LIKE ?")
        values.append(f"%{location}%")
    if start_time:
        clauses.append("timestamp >= ?")
        values.append(start_time.replace("T", " "))
    if end_time:
        clauses.append("timestamp <= ?")
        values.append(end_time.replace("T", " "))
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, values

def fetch_observations(location=None, start_time=None, end_time=None):
    where, values = build_filters(location, start_time, end_time)
    with get_connection() as conn:
        result = conn.execute(
            "SELECT * FROM observations" + where + " ORDER BY timestamp DESC",
            values
        ).fetchall()
    return [dict(row) for row in result]

@app.get("/")
def home():
    return {
        "message": "Welcome to SmartFlow Admin Dashboard API",
        "docs": "/docs",
        "module": "Module 6 - Admin Dashboard (Melvin)"
    }

@app.get("/api/dashboard/summary")
def dashboard_summary(
    location: Optional[str] = Query(None, description="Filter by location name"),
    start_time: Optional[str] = Query(None, description="Start: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS"),
    end_time: Optional[str] = Query(None, description="End: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS")
):
    """Return total vehicle observations and average parking occupancy."""
    records = fetch_observations(location, start_time, end_time)
    if not records:
        return {
            "records": 0, "vehicle_count": 0, "parking_capacity": 0,
            "occupied_spaces": 0, "available_spaces": 0,
            "occupancy_percentage": 0
        }

    vehicle_count = sum(r["vehicle_count"] for r in records)
    capacity = sum(r["parking_total"] for r in records)
    occupied = sum(r["parking_occupied"] for r in records)
    available = capacity - occupied
    occupancy = round((occupied / capacity) * 100, 2) if capacity else 0

    return {
        "records": len(records),
        "vehicle_count": vehicle_count,
        "parking_capacity": capacity,
        "occupied_spaces": occupied,
        "available_spaces": available,
        "occupancy_percentage": occupancy
    }

@app.get("/api/roads")
def monitor_roads(
    location: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    """Monitor multiple roads and show the latest vehicle count per road."""
    records = fetch_observations(location, start_time, end_time)
    latest = {}
    for row in records:  # records are newest first
        if row["road_id"] not in latest:
            latest[row["road_id"]] = {
                "road_id": row["road_id"],
                "road_name": row["road_name"],
                "location": row["location"],
                "timestamp": row["timestamp"],
                "vehicle_count": row["vehicle_count"]
            }
    return list(latest.values())

@app.get("/api/parking")
def monitor_parking(
    location: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    """Show the latest occupancy and occupancy percentage per parking facility."""
    records = fetch_observations(location, start_time, end_time)
    latest = {}
    for row in records:
        if row["parking_id"] not in latest:
            total = row["parking_total"]
            occupied = row["parking_occupied"]
            latest[row["parking_id"]] = {
                "parking_id": row["parking_id"],
                "parking_name": row["parking_name"],
                "location": row["location"],
                "timestamp": row["timestamp"],
                "total_spaces": total,
                "occupied_spaces": occupied,
                "available_spaces": total - occupied,
                "occupancy_percentage": round(occupied / total * 100, 2) if total else 0
            }
    return list(latest.values())

@app.get("/api/observations")
def list_observations(
    location: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000)
):
    """Filter raw records by location and time."""
    return fetch_observations(location, start_time, end_time)[:limit]

@app.get("/api/reports/{period}")
def generate_report(
    period: str,
    location: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
):
    """
    Generate daily, weekly, or monthly summaries.
    Weekly periods start on Monday. Dates are inclusive.
    """
    if period not in {"daily", "weekly", "monthly"}:
        raise HTTPException(status_code=400, detail="period must be daily, weekly, or monthly")

    start_time = start_date.isoformat() if start_date else None
    end_time = end_date.isoformat() + "T23:59:59" if end_date else None
    records = fetch_observations(location, start_time, end_time)

    grouped = {}
    for row in records:
        record_date = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S").date()
        if period == "daily":
            key = record_date.isoformat()
        elif period == "weekly":
            monday = record_date - timedelta(days=record_date.weekday())
            key = f"Week starting {monday.isoformat()}"
        else:
            key = record_date.strftime("%Y-%m")

        bucket = grouped.setdefault(key, {
            "period": key, "observations": 0, "vehicle_count": 0,
            "parking_capacity": 0, "occupied_spaces": 0
        })
        bucket["observations"] += 1
        bucket["vehicle_count"] += row["vehicle_count"]
        bucket["parking_capacity"] += row["parking_total"]
        bucket["occupied_spaces"] += row["parking_occupied"]

    report = []
    for bucket in sorted(grouped.values(), key=lambda item: item["period"]):
        capacity = bucket["parking_capacity"]
        occupied = bucket["occupied_spaces"]
        bucket["available_spaces"] = capacity - occupied
        bucket["occupancy_percentage"] = round(occupied / capacity * 100, 2) if capacity else 0
        report.append(bucket)

    return {
        "report_type": period,
        "location": location or "All locations",
        "from": start_date.isoformat() if start_date else None,
        "to": end_date.isoformat() if end_date else None,
        "report": report
    }

@app.get("/api/health")
def health():
    return {"status": "ok", "database": str(DB_FILE.name)}
