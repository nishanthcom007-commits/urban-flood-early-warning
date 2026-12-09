"""Flask backend for Urban Flood Early Warning for Underpasses."""

import csv
import io
import os
import sqlite3
from datetime import datetime
from flask import Flask, Response, jsonify, render_template, request

from classifier import evaluate_reading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = (
    "/tmp/readings.db"
    if os.environ.get("VERCEL")
    else os.path.join(BASE_DIR, "readings.db")
)

app = Flask(__name__)


def get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Create a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """Initialize the readings table if it does not exist."""
    with get_db_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level_cm REAL NOT NULL,
                status TEXT NOT NULL,
                alert_triggered INTEGER NOT NULL
            )
            """
        )
        conn.commit()


def fetch_readings(limit: int = 50, db_path: str = DB_PATH):
    """Fetch recent readings ordered newest-first."""
    with get_db_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, timestamp, level_cm, status, alert_triggered
            FROM readings
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "timestamp": row["timestamp"],
            "level_cm": row["level_cm"],
            "status": row["status"],
            "alert_triggered": bool(row["alert_triggered"]),
        }
        for row in rows
    ]


@app.route("/")
def index():
    """Serve the live monitoring dashboard."""
    return render_template("index.html")


@app.route("/api/readings", methods=["GET"])
def get_readings():
    """Return recorded readings from SQLite."""
    return jsonify({"readings": fetch_readings()})


@app.route("/api/readings", methods=["POST"])
def submit_reading():
    """Validate, classify, and log a water-level reading."""
    payload = request.get_json(silent=True) or {}
    raw_level = payload.get("level_cm")

    result = evaluate_reading(raw_level)
    if not result["valid"]:
        return jsonify(result), 400

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO readings (timestamp, level_cm, status, alert_triggered)
            VALUES (?, ?, ?, ?)
            """,
            (
                timestamp,
                result["level_cm"],
                result["status"],
                1 if result["alert_triggered"] else 0,
            ),
        )
        conn.commit()
        reading_id = cursor.lastrowid

    result["id"] = reading_id
    result["timestamp"] = timestamp
    return jsonify(result), 201


@app.route("/api/readings", methods=["DELETE"])
def clear_readings():
    """Clear all recorded readings from SQLite."""
    with get_db_connection() as conn:
        conn.execute("DELETE FROM readings")
        conn.commit()
    return jsonify({"cleared": True, "readings": []})


@app.route("/api/readings/export", methods=["GET"])
def export_readings_csv():
    """Export all recorded readings as readings_log.csv."""
    with get_db_connection() as conn:
        rows = conn.execute(
            """
            SELECT timestamp, level_cm, status, alert_triggered
            FROM readings
            ORDER BY id DESC
            """
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["timestamp", "level_cm", "status", "alert_triggered"])
    for row in rows:
        writer.writerow(
            [
                row["timestamp"],
                row["level_cm"],
                row["status"],
                "YES" if row["alert_triggered"] else "NO",
            ]
        )

    csv_content = output.getvalue()
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=readings_log.csv"},
    )


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
