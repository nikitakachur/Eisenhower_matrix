from flask import Flask, jsonify, request, render_template
import sqlite3
from datetime import date
import os
import webbrowser
import threading

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.db")


def get_priority(urgency, importance):
    if urgency == "Urgent" and importance == "Important":      return 1
    if urgency == "Not Urgent" and importance == "Important":  return 2
    if urgency == "Urgent" and importance == "Not Important":  return 3
    return 4


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            title            TEXT    NOT NULL,
            urgency          TEXT    NOT NULL,
            importance       TEXT    NOT NULL,
            priority         INTEGER NOT NULL,
            created_date     TEXT    NOT NULL,
            status           TEXT    DEFAULT 'active',
            days_in_progress INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    # Auto-mark tasks never touched as overdue
    today = date.today().isoformat()
    conn.execute(
        "UPDATE tasks SET status = 'overdue' WHERE status = 'active' AND created_date < ?",
        (today,)
    )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/tasks")
def get_tasks():
    conn = get_db()
    try:
        rows = conn.execute("""
            SELECT * FROM tasks
            ORDER BY priority ASC,
                     CASE status WHEN 'overdue' THEN 2 WHEN 'in_progress' THEN 1 ELSE 0 END ASC,
                     created_date ASC
        """).fetchall()
        return jsonify([dict(r) for r in rows])
    finally:
        conn.close()


@app.route("/api/tasks/top")
def get_top():
    conn = get_db()
    try:
        row = conn.execute("""
            SELECT * FROM tasks
            ORDER BY priority ASC,
                     CASE status WHEN 'overdue' THEN 2 WHEN 'in_progress' THEN 1 ELSE 0 END ASC,
                     created_date ASC
            LIMIT 1
        """).fetchone()
        return jsonify(dict(row) if row else None)
    finally:
        conn.close()


@app.route("/api/tasks", methods=["POST"])
def add_task():
    d = request.json
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO tasks (title, urgency, importance, priority, created_date) VALUES (?,?,?,?,?)",
            (d["title"], d["urgency"], d["importance"],
             get_priority(d["urgency"], d["importance"]),
             date.today().isoformat())
        )
        conn.commit()
        return jsonify({"ok": True})
    finally:
        conn.close()


@app.route("/api/tasks/<int:tid>", methods=["PUT"])
def update_task(tid):
    d = request.json
    conn = get_db()
    try:
        conn.execute(
            "UPDATE tasks SET title=?, urgency=?, importance=?, priority=? WHERE id=?",
            (d["title"], d["urgency"], d["importance"],
             get_priority(d["urgency"], d["importance"]), tid)
        )
        conn.commit()
        return jsonify({"ok": True})
    finally:
        conn.close()


@app.route("/api/tasks/<int:tid>", methods=["DELETE"])
def delete_task(tid):
    conn = get_db()
    try:
        conn.execute("DELETE FROM tasks WHERE id=?", (tid,))
        conn.commit()
        return jsonify({"ok": True})
    finally:
        conn.close()


@app.route("/api/tasks/<int:tid>/complete", methods=["POST"])
def complete_task(tid):
    conn = get_db()
    try:
        conn.execute("DELETE FROM tasks WHERE id=?", (tid,))
        conn.commit()
        return jsonify({"ok": True})
    finally:
        conn.close()


@app.route("/api/tasks/<int:tid>/rollover", methods=["POST"])
def rollover_task(tid):
    conn = get_db()
    try:
        conn.execute("""
            UPDATE tasks
            SET status = 'in_progress',
                days_in_progress = days_in_progress + 1,
                created_date = ?
            WHERE id = ?
        """, (date.today().isoformat(), tid))
        conn.commit()
        return jsonify({"ok": True})
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    threading.Timer(1, lambda: webbrowser.open("http://localhost:5001")).start()
    app.run(port=5001, debug=False)
