import tkinter as tk
from tkinter import ttk, font
import sqlite3
from datetime import date
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks_desktop.db")

# ─── Colors ───────────────────────────────────────────────────────────────────
BG         = "#0f0f1a"
CARD_BG    = "#1e1e2e"
PANEL_BG   = "#252535"
BTN_BG     = "#2a2a3e"
BTN_HOV    = "#3a3a4e"
RED_BG     = "#2a1515"
RED_HOV    = "#4a2525"
TEXT       = "#ffffff"
TEXT_DIM   = "#666677"
BLUE       = "#4a90d9"
BLUE_HOV   = "#5aa0e9"

PRIORITY_LABELS = {
    1: ("Do First",  "#e74c3c"),
    2: ("Schedule",  "#2ecc71"),
    3: ("Delegate",  "#f39c12"),
    4: ("Eliminate", "#95a5a6"),
}

def get_priority(urgency, importance):
    if urgency == "Urgent" and importance == "Important":       return 1
    if urgency == "Not Urgent" and importance == "Important":   return 2
    if urgency == "Urgent" and importance == "Not Important":   return 3
    return 4


# ─── Database ─────────────────────────────────────────────────────────────────

class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                title          TEXT    NOT NULL,
                urgency        TEXT    NOT NULL,
                importance     TEXT    NOT NULL,
                priority       INTEGER NOT NULL,
                created_date   TEXT    NOT NULL,
                is_overdue     INTEGER DEFAULT 0,
                rollover_count INTEGER DEFAULT 0
            )
        """)
        self.conn.commit()
        today = date.today().isoformat()
        self.conn.execute(
            "UPDATE tasks SET is_overdue = 1 WHERE created_date < ? AND is_overdue = 0",
            (today,)
        )
        self.conn.commit()

    def add_task(self, title, urgency, importance):
        self.conn.execute(
            "INSERT INTO tasks (title, urgency, importance, priority, created_date) VALUES (?,?,?,?,?)",
            (title, urgency, importance, get_priority(urgency, importance), date.today().isoformat())
        )
        self.conn.commit()

    def get_tasks(self):
        return self.conn.execute("""
            SELECT id, title, urgency, importance, priority, created_date, is_overdue, rollover_count
            FROM tasks ORDER BY priority ASC, is_overdue DESC, created_date ASC
        """).fetchall()

    def get_top_task(self):
        return self.conn.execute("""
            SELECT id, title, urgency, importance, priority, created_date, is_overdue, rollover_count
            FROM tasks ORDER BY priority ASC, is_overdue DESC, created_date ASC LIMIT 1
        """).fetchone()

    def delete_task(self, tid):
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (tid,))
        self.conn.commit()

    def rollover_task(self, tid):
        self.conn.execute(
            "UPDATE tasks SET is_overdue = 0, rollover_count = rollover_count + 1, created_date = ? WHERE id = ?",
            (date.today().isoformat(), tid)
        )
        self.conn.commit()

    def update_task(self, tid, title, urgency, importance):
        self.conn.execute(
            "UPDATE tasks SET title=?, urgency=?, importance=?, priority=? WHERE id=?",
            (title, urgency, importance, get_priority(urgency, importance), tid)
        )
        self.conn.commit()

    def close(self):
        self.conn.close()


# ─── Helpers ──────────────────────────────────────────────────────────────────

def make_button(parent, text, command, bg=BTN_BG, fg=TEXT, width=None, height=32, font_size=13, bold=False):
    weight = "bold" if bold else "normal"
    kw = dict(
        text=text, command=command,
        bg=bg, fg=fg, activebackground=BTN_HOV, activeforeground=TEXT,
        relief="flat", bd=0, cursor="hand2",
        font=("Helvetica", font_size, weight),
        padx=14, pady=6
    )
    if width:
        kw["width"] = width
    btn = tk.Button(parent, **kw)

    def on_enter(e): btn.config(bg=BTN_HOV if bg == BTN_BG else _lighten(bg))
    def on_leave(e): btn.config(bg=bg)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn

def _lighten(color):
    mapping = {RED_BG: RED_HOV, BLUE: BLUE_HOV}
    return mapping.get(color, BTN_HOV)

def badge(parent, text, bg_color, fg_color="white", font_size=11):
    return tk.Label(parent, text=f"  {text}  ", bg=bg_color, fg=fg_color,
                    font=("Helvetica", font_size, "bold"), padx=2, pady=2)

def label(parent, text, size=14, color=TEXT, bold=False, wrap=0):
    weight = "bold" if bold else "normal"
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=("Helvetica", size, weight), wraplength=wrap, justify="left")


# ─── Add / Edit Dialog ────────────────────────────────────────────────────────

class AddTaskDialog(tk.Toplevel):
    def __init__(self, parent, db, on_success, task=None):
        super().__init__(parent)
        self.db = db
        self.on_success = on_success
        self.task = task
        self.configure(bg=CARD_BG)
        self.title("Edit Task" if task else "New Task")
        self.geometry("420x310")
        self.resizable(False, False)
        self.grab_set()
        self.after(50, self._center)
        self._build()

    def _center(self):
        p = self.master
        x = p.winfo_x() + (p.winfo_width() - 420) // 2
        y = p.winfo_y() + (p.winfo_height() - 310) // 2
        self.geometry(f"+{x}+{y}")

    def _build(self):
        pad = dict(padx=28, pady=0)

        label(self, "Task name", size=12, color=TEXT_DIM).pack(anchor="w", padx=28, pady=(22, 4))
        self.name_var = tk.StringVar(value=self.task[1] if self.task else "")
        name_entry = tk.Entry(
            self, textvariable=self.name_var, bg=PANEL_BG, fg=TEXT,
            insertbackground=TEXT, relief="flat", font=("Helvetica", 14),
            bd=0
        )
        name_entry.pack(fill="x", padx=28, ipady=8)
        name_entry.focus_set()
        name_entry.bind("<Return>", lambda e: self._submit())

        label(self, "Urgency", size=12, color=TEXT_DIM).pack(anchor="w", padx=28, pady=(16, 4))
        self.urgency_var = tk.StringVar(value=self.task[2] if self.task else "Urgent")
        self._option_row(["Urgent", "Not Urgent"], self.urgency_var)

        label(self, "Importance", size=12, color=TEXT_DIM).pack(anchor="w", padx=28, pady=(14, 4))
        self.importance_var = tk.StringVar(value=self.task[3] if self.task else "Important")
        self._option_row(["Important", "Not Important"], self.importance_var)

        btn = make_button(self, "Save" if self.task else "Add Task", self._submit,
                          bg=BLUE, fg=TEXT, bold=True, font_size=14)
        btn.pack(fill="x", padx=28, pady=22, ipady=6)

    def _option_row(self, options, var):
        row = tk.Frame(self, bg=CARD_BG)
        row.pack(fill="x", padx=28)
        for opt in options:
            rb = tk.Radiobutton(
                row, text=opt, variable=var, value=opt,
                bg=CARD_BG, fg=TEXT, selectcolor=PANEL_BG,
                activebackground=CARD_BG, activeforeground=TEXT,
                font=("Helvetica", 13), cursor="hand2"
            )
            rb.pack(side="left", padx=(0, 20))

    def _submit(self):
        title = self.name_var.get().strip()
        if not title:
            return
        if self.task:
            self.db.update_task(self.task[0], title, self.urgency_var.get(), self.importance_var.get())
        else:
            self.db.add_task(title, self.urgency_var.get(), self.importance_var.get())
        self.on_success()
        self.destroy()


# ─── Done Dialog ──────────────────────────────────────────────────────────────

class DoneDialog(tk.Toplevel):
    def __init__(self, parent, task, on_yes, on_no):
        super().__init__(parent)
        self.configure(bg=CARD_BG)
        self.title("")
        self.geometry("400x180")
        self.resizable(False, False)
        self.grab_set()
        self.after(50, self._center)
        self._build(task, on_yes, on_no)

    def _center(self):
        p = self.master
        x = p.winfo_x() + (p.winfo_width() - 400) // 2
        y = p.winfo_y() + (p.winfo_height() - 180) // 2
        self.geometry(f"+{x}+{y}")

    def _build(self, task, on_yes, on_no):
        label(self, "Did you fully complete this task?", size=15, bold=True).pack(pady=(28, 6), padx=24)
        label(self, f'"{task[1]}"', size=12, color=TEXT_DIM, wrap=350).pack(pady=(0, 20), padx=24)

        row = tk.Frame(self, bg=CARD_BG)
        row.pack(fill="x", padx=24)

        def do_no():
            self.destroy(); on_no()
        def do_yes():
            self.destroy(); on_yes()

        make_button(row, "Not fully — roll to tomorrow", do_no, bg=BTN_BG, font_size=12).pack(
            side="left", expand=True, fill="x", padx=(0, 6), ipady=4)
        make_button(row, "Yes, done! ✓", do_yes, bg=BLUE, bold=True, font_size=12).pack(
            side="left", expand=True, fill="x", padx=(6, 0), ipady=4)


# ─── Focus View ───────────────────────────────────────────────────────────────

class FocusView(tk.Frame):
    def __init__(self, parent, db, on_list, on_add):
        super().__init__(parent, bg=BG)
        self.db = db
        self.on_list = on_list
        self.on_add = on_add
        self._build_chrome()
        self.task_area = tk.Frame(self, bg=BG)
        self.task_area.pack(fill="both", expand=True, padx=40, pady=(10, 40))
        self.refresh()

    def _build_chrome(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=30, pady=(22, 0))
        label(bar, "Focus", size=20, bold=True).pack(side="left")
        make_button(bar, "All Tasks", self.on_list, bg=BTN_BG, width=10).pack(side="right")
        make_button(bar, "+ Add", self.on_add, bg=BLUE, width=7).pack(side="right", padx=(0, 10))

    def _clear(self):
        for w in self.task_area.winfo_children():
            w.destroy()

    def refresh(self):
        self._clear()
        task = self.db.get_top_task()
        if task:
            self._show_task(task)
        else:
            self._show_empty()

    def _show_empty(self):
        label(self.task_area, "All clear! 🎉\nNothing left to do.",
              size=22, bold=True, color="#444444").place(relx=0.5, rely=0.5, anchor="center")

    def _show_task(self, task):
        card = tk.Frame(self.task_area, bg=CARD_BG)
        card.place(relx=0, rely=0, relwidth=1, relheight=1)

        inner = tk.Frame(card, bg=CARD_BG)
        inner.pack(fill="both", expand=True, padx=30, pady=25)

        # Badges row
        badge_row = tk.Frame(inner, bg=CARD_BG)
        badge_row.pack(anchor="w")
        lbl_text, lbl_color = PRIORITY_LABELS[task[4]]
        badge(badge_row, lbl_text, lbl_color).pack(side="left")
        if task[6]:
            badge(badge_row, f"⚠ overdue · rolled {task[7]}x", "#3a1515", "#e74c3c").pack(
                side="left", padx=(8, 0))

        # Title
        label(inner, task[1], size=28, bold=True, wrap=520).pack(anchor="w", pady=(16, 0))

        # Meta
        label(inner, f"{task[2]}  ·  {task[3]}", size=13, color=TEXT_DIM).pack(anchor="w", pady=(6, 0))

        # Spacer
        tk.Frame(inner, bg=CARD_BG).pack(expand=True)

        # Done button
        done_btn = make_button(inner, "Mark as Done  ✓", lambda: self._mark_done(task),
                               bg=BLUE, bold=True, font_size=15)
        done_btn.pack(fill="x", ipady=10)

    def _mark_done(self, task):
        DoneDialog(
            self.winfo_toplevel(), task,
            on_yes=lambda: (self.db.delete_task(task[0]), self.refresh()),
            on_no=lambda: (self.db.rollover_task(task[0]), self.refresh())
        )


# ─── Task List View ───────────────────────────────────────────────────────────

class TaskListView(tk.Frame):
    def __init__(self, parent, db, on_back, on_add):
        super().__init__(parent, bg=BG)
        self.db = db
        self.on_back = on_back
        self.on_add = on_add
        self._build_chrome()
        self._build_scroll()
        self.refresh()

    def _build_chrome(self):
        bar = tk.Frame(self, bg=BG)
        bar.pack(fill="x", padx=30, pady=(22, 0))
        make_button(bar, "← Focus", self.on_back, bg=BTN_BG, width=9).pack(side="left")
        label(bar, "All Tasks", size=20, bold=True).pack(side="left", padx=14)
        make_button(bar, "+ Add", self.on_add, bg=BLUE, width=7).pack(side="right")

    def _build_scroll(self):
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=20, pady=12)

        canvas = tk.Canvas(container, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.scroll_frame = tk.Frame(canvas, bg=BG)

        self.scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        canvas.bind_all("<Button-4>", lambda e: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda e: canvas.yview_scroll(1, "units"))

    def refresh(self):
        for w in self.scroll_frame.winfo_children():
            w.destroy()

        tasks = self.db.get_tasks()
        if not tasks:
            label(self.scroll_frame, "No tasks yet. Add one!", size=14, color=TEXT_DIM).pack(pady=40)
            return

        for task in tasks:
            self._row(task)

    def _row(self, task):
        lbl_text, lbl_color = PRIORITY_LABELS[task[4]]
        row_bg = RED_BG if task[6] else CARD_BG

        row = tk.Frame(self.scroll_frame, bg=row_bg)
        row.pack(fill="x", pady=4, padx=4)

        inner = tk.Frame(row, bg=row_bg)
        inner.pack(fill="x", padx=14, pady=10)

        left = tk.Frame(inner, bg=row_bg)
        left.pack(side="left", fill="x", expand=True)

        br = tk.Frame(left, bg=row_bg)
        br.pack(anchor="w")
        tk.Label(br, text=f"  {lbl_text}  ", bg=lbl_color, fg="white",
                 font=("Helvetica", 11, "bold"), padx=2, pady=1).pack(side="left")
        if task[6]:
            tk.Label(br, text="  ⚠ overdue  ", bg="#3a1515", fg="#e74c3c",
                     font=("Helvetica", 11), padx=2, pady=1).pack(side="left", padx=(6, 0))

        tk.Label(left, text=task[1], bg=row_bg, fg=TEXT,
                 font=("Helvetica", 14, "bold"), anchor="w").pack(anchor="w", pady=(4, 0))
        tk.Label(left, text=f"{task[2]}  ·  {task[3]}", bg=row_bg, fg=TEXT_DIM,
                 font=("Helvetica", 12), anchor="w").pack(anchor="w")

        right = tk.Frame(inner, bg=row_bg)
        right.pack(side="right")

        make_button(right, "Edit", lambda t=task: self._edit(t), bg=BTN_BG, width=5).pack(
            side="left", padx=(0, 6))
        make_button(right, "Delete", lambda t=task: self._delete(t[0]), bg=RED_BG, width=6).pack(
            side="left")

    def _edit(self, task):
        AddTaskDialog(self.winfo_toplevel(), self.db, on_success=self.refresh, task=task)

    def _delete(self, tid):
        self.db.delete_task(tid)
        self.refresh()


# ─── App ──────────────────────────────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Eisenhower Focus")
        self.geometry("700x540")
        self.minsize(620, 480)
        self.configure(bg=BG)

        self.db = Database()
        self.focus_view = None
        self.list_view = None
        self._show_focus()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _show_focus(self):
        if self.list_view:
            self.list_view.pack_forget()
        if not self.focus_view:
            self.focus_view = FocusView(self, self.db, on_list=self._show_list, on_add=self._add_task)
        else:
            self.focus_view.refresh()
        self.focus_view.pack(fill="both", expand=True)

    def _show_list(self):
        if self.focus_view:
            self.focus_view.pack_forget()
        if not self.list_view:
            self.list_view = TaskListView(self, self.db, on_back=self._show_focus, on_add=self._add_task)
        else:
            self.list_view.refresh()
        self.list_view.pack(fill="both", expand=True)

    def _add_task(self):
        def on_done():
            if self.focus_view and self.focus_view.winfo_ismapped():
                self.focus_view.refresh()
            if self.list_view and self.list_view.winfo_ismapped():
                self.list_view.refresh()
        AddTaskDialog(self, self.db, on_success=on_done)

    def _on_close(self):
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
