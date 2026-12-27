# confirm_window.py — the buyer's own Yes or No before anything costs credits or hours. It runs as its own process on this PC.
#   python -X utf8 confirm_window.py <json: {"what": "...", "cost": "...", "note": "..."}>
# Prints YES only when the Yes button was pressed. Enter on the default button, Esc or closing the window all mean No, so a stray key spends nothing.
import json, sys
import tkinter as tk

TITLE = "RobloxToongineer: please confirm"


def build(info, answer):
    root = tk.Tk(); root.title(TITLE); root.geometry("560x270"); root.resizable(False, False); root.attributes("-topmost", True)
    tk.Label(root, text=info["what"], font=("Segoe UI", 13, "bold"), wraplength=520, justify="center").pack(pady=(18, 8))
    tk.Label(root, text=info["cost"], font=("Segoe UI", 11), wraplength=520, justify="center").pack(pady=2)
    if info.get("note"):
        tk.Label(root, text=info["note"], font=("Segoe UI", 10, "bold"), fg="#b45309", wraplength=520, justify="center").pack(pady=(6, 2))
    tk.Label(root, text="Nothing happens unless you press Yes.", font=("Segoe UI", 9), fg="#555555").pack(pady=(6, 0))
    row = tk.Frame(root); row.pack(pady=14)

    def choose(value):
        answer.append(value); root.destroy()

    no = tk.Button(row, text="No", width=14, command=lambda: choose("NO"))
    yes = tk.Button(row, text="Yes", width=14, command=lambda: choose("YES"))
    no.pack(side="left", padx=8); yes.pack(side="left", padx=8)
    for b in (no, yes):
        b.bind("<Return>", lambda e: e.widget.invoke())
    root.bind("<Escape>", lambda e: choose("NO"))
    root.protocol("WM_DELETE_WINDOW", lambda: choose("NO"))
    no.focus_force()
    return root


if __name__ == "__main__":
    answer = []
    build(json.loads(sys.argv[1]), answer).mainloop()
    print(answer[0] if answer else "NO")
