"""A small, local journal for daily to-do lists."""

from __future__ import annotations

import json
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk


DATA_FILE = Path(__file__).with_name("daybook_data.txt")


def load_data() -> dict:
    try:
        with DATA_FILE.open("r", encoding="utf-8") as data_file:
            data = json.load(data_file)
        if isinstance(data, dict) and isinstance(data.get("entries", {}), dict):
            return {"owner": str(data.get("owner", "")), "entries": data.get("entries", {})}
    except (OSError, json.JSONDecodeError):
        pass
    return {"owner": "", "entries": {}}


class DaybookApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.data = load_data()
        self.today = date.today().isoformat()
        self.data["entries"].setdefault(self.today, [])
        self.root.title("Daybook")
        self.root.geometry("680x620")
        self.root.minsize(480, 440)
        self.root.configure(bg="#f5f2ec")
        self._style()
        self._build()
        self._save()
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f2ec")
        style.configure("TLabel", background="#f5f2ec", foreground="#292c2b", font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Georgia", 25, "bold"), foreground="#264b43")
        style.configure("Date.TLabel", font=("Segoe UI", 11), foreground="#68736e")
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 7))
        style.configure("Accent.TButton", background="#32665a", foreground="white")
        style.map("Accent.TButton", background=[("active", "#264b43")])

    def _build(self) -> None:
        outer = ttk.Frame(self.root, padding=(30, 24))
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="DAYBOOK", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="A little space to plan your day.", style="Date.TLabel").pack(anchor="w", pady=(2, 22))

        ttk.Label(outer, text="This Journal belongs to:", font=("Segoe UI", 11, "bold")).pack(anchor="w")
        self.owner_var = tk.StringVar(value=self.data["owner"])
        owner = ttk.Entry(outer, textvariable=self.owner_var, font=("Segoe UI", 12))
        owner.pack(fill="x", pady=(7, 20), ipady=5)
        self.owner_var.trace_add("write", self._owner_changed)

        header = ttk.Frame(outer)
        header.pack(fill="x")
        ttk.Label(header, text="Today's to-do list", font=("Georgia", 17, "bold"), foreground="#264b43").pack(side="left")
        ttk.Label(header, text=date.today().strftime("%A, %B %d, %Y").replace(" 0", " "), style="Date.TLabel").pack(side="right")

        add_row = ttk.Frame(outer)
        add_row.pack(fill="x", pady=(14, 12))
        self.entry_var = tk.StringVar()
        entry = ttk.Entry(add_row, textvariable=self.entry_var, font=("Segoe UI", 11))
        entry.pack(side="left", fill="x", expand=True, ipady=6)
        entry.bind("<Return>", lambda _event: self._add_entry())
        ttk.Button(add_row, text="Add task", style="Accent.TButton", command=self._add_entry).pack(side="left", padx=(9, 0))

        list_frame = ttk.Frame(outer)
        list_frame.pack(fill="both", expand=True)
        self.list_canvas = tk.Canvas(list_frame, bg="#fffefa", highlightthickness=1, highlightbackground="#e5e1d8")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.list_canvas.yview)
        self.list_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.list_canvas.pack(side="left", fill="both", expand=True)
        self.list_inner = tk.Frame(self.list_canvas, bg="#fffefa")
        self.canvas_window = self.list_canvas.create_window((0, 0), window=self.list_inner, anchor="nw")
        self.list_inner.bind("<Configure>", lambda _event: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>", lambda event: self.list_canvas.itemconfigure(self.canvas_window, width=event.width))
        self._render_entries()

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(16, 0))
        ttk.Label(footer, text="Your journal is saved on this computer.", style="Date.TLabel").pack(side="left")
        ttk.Button(footer, text="Past days", command=self._show_history).pack(side="right")

    def _owner_changed(self, *_args: object) -> None:
        self.data["owner"] = self.owner_var.get()
        self._save()

    def _add_entry(self) -> None:
        text = self.entry_var.get().strip()
        if not text:
            return
        self.data["entries"].setdefault(self.today, []).append({"text": text, "done": False})
        self.entry_var.set("")
        self._save()
        self._render_entries()

    def _render_entries(self) -> None:
        for child in self.list_inner.winfo_children():
            child.destroy()
        tasks = self.data["entries"].get(self.today, [])
        if not tasks:
            tk.Label(self.list_inner, text="Nothing on your list yet. Add a task to get started.", bg="#fffefa", fg="#8a918d", font=("Segoe UI", 11), pady=24).pack(fill="x")
            return
        for index, task in enumerate(tasks):
            row = tk.Frame(self.list_inner, bg="#fffefa", padx=14, pady=9)
            row.pack(fill="x")
            done = tk.BooleanVar(value=bool(task.get("done", False)))
            color = "#929894" if done.get() else "#292c2b"
            check = tk.Checkbutton(row, variable=done, bg="#fffefa", activebackground="#fffefa", command=lambda i=index, v=done: self._toggle(i, v))
            check.pack(side="left")
            label = tk.Label(row, text=task.get("text", ""), bg="#fffefa", fg=color, font=("Segoe UI", 11), anchor="w", justify="left", wraplength=430)
            label.pack(side="left", fill="x", expand=True, padx=(4, 10))
            if done.get():
                label.configure(font=("Segoe UI", 11, "overstrike"))
            tk.Button(row, text="×", relief="flat", bg="#fffefa", fg="#8a918d", activebackground="#fffefa", command=lambda i=index: self._delete(i)).pack(side="right")
            tk.Frame(self.list_inner, bg="#eeeae2", height=1).pack(fill="x", padx=14)

    def _toggle(self, index: int, value: tk.BooleanVar) -> None:
        self.data["entries"][self.today][index]["done"] = value.get()
        self._save()
        self._render_entries()

    def _delete(self, index: int) -> None:
        del self.data["entries"][self.today][index]
        self._save()
        self._render_entries()

    def _show_history(self) -> None:
        past_days = sorted((day for day in self.data["entries"] if day < self.today), reverse=True)
        window = tk.Toplevel(self.root)
        window.title("Past days · Daybook")
        window.geometry("520x480")
        window.configure(bg="#f5f2ec")
        window.transient(self.root)
        body = ttk.Frame(window, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Past days", style="Title.TLabel").pack(anchor="w", pady=(0, 14))
        if not past_days:
            ttk.Label(body, text="Your earlier to-do lists will appear here.", style="Date.TLabel").pack(anchor="w")
            return
        day_list = tk.Listbox(body, width=21, font=("Segoe UI", 10), relief="flat", activestyle="none", exportselection=False)
        day_list.pack(side="left", fill="y")
        detail = tk.Text(body, wrap="word", font=("Segoe UI", 11), padx=12, pady=10, bg="#fffefa", fg="#292c2b", relief="flat", state="disabled")
        detail.pack(side="left", fill="both", expand=True, padx=(12, 0))
        for day in past_days:
            day_list.insert("end", date.fromisoformat(day).strftime("%a, %b %d, %Y"))

        def select_day(_event: object = None) -> None:
            selection = day_list.curselection()
            if not selection:
                return
            chosen = past_days[selection[0]]
            lines = [f"{'✓' if task.get('done') else '○'}  {task.get('text', '')}" for task in self.data["entries"].get(chosen, [])]
            detail.configure(state="normal")
            detail.delete("1.0", "end")
            detail.insert("1.0", "\n".join(lines) if lines else "No tasks were recorded for this day.")
            detail.configure(state="disabled")

        day_list.bind("<<ListboxSelect>>", select_day)
        day_list.selection_set(0)
        select_day()

    def _save(self) -> None:
        try:
            with DATA_FILE.open("w", encoding="utf-8") as data_file:
                json.dump(self.data, data_file, ensure_ascii=False, indent=2)
        except OSError as error:
            messagebox.showerror("Couldn't save journal", f"Your journal could not be saved:\n{error}", parent=self.root)

    def _close(self) -> None:
        self._save()
        self.root.destroy()


if __name__ == "__main__":
    app_root = tk.Tk()
    DaybookApp(app_root)
    app_root.mainloop()
