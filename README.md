# Eisenhower Matrix — Focus Task Manager

A minimal productivity tool built around the **Eisenhower Matrix** — a decision framework that sorts tasks by urgency and importance so you always know what to work on next.

## What it does

Every task is placed into one of four quadrants:

| Quadrant | Urgency | Importance | Action |
|----------|---------|------------|--------|
| **Do First** | Urgent | Important | Handle immediately |
| **Schedule** | Not Urgent | Important | Plan for later |
| **Delegate** | Urgent | Not Important | Hand off if possible |
| **Eliminate** | Not Urgent | Not Important | Drop it |

The app surfaces your single highest-priority task front and center so you can focus on one thing at a time. When you finish, it asks whether you completed it fully — or rolls it over to tomorrow if not.

## Two versions

### Web app (`app.py`) — recommended
A Flask backend with a terminal-aesthetic frontend. Runs in your browser.

```bash
pip install -r requirements.txt
python app.py
```

Opens automatically at `http://localhost:5001`.

### Desktop app (`main.py`)
A native GUI built with `tkinter` (no extra pip dependencies — part of the Python standard library).

```bash
python main.py
```

> **Linux users:** `tkinter` may not be pre-installed. Run `sudo apt install python3-tk` (Debian/Ubuntu) or the equivalent for your distro.

## Features

- Add, edit, and delete tasks
- Automatic priority sorting (Do First → Schedule → Delegate → Eliminate)
- Tasks not completed today are flagged as **overdue**
- "Continue Tomorrow" rollover with a day counter
- Focus view shows one task at a time; List view shows everything
- Data stored locally in a SQLite database (`tasks.db` for the web app, `tasks_desktop.db` for the desktop app)

## Stack

- **Backend**: Python, Flask, SQLite
- **Frontend**: Vanilla JS, CSS (no frameworks)
- **Desktop alt**: Python `tkinter`

## Requirements

Python 3.9+ and the packages in `requirements.txt` (for the web version only).
