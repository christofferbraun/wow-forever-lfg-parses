"""First-run credentials dialog and config editor."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

from .autostart import set_autostart
from .config import credentials_ready, load_config, save_config


def prompt_config(force: bool = False) -> dict:
    data = load_config()
    if credentials_ready(data) and not force:
        return data

    root = tk.Tk()
    root.title("Forever LFG Parses")
    root.resizable(False, False)

    client_id = tk.StringVar(value=data.get("client_id") or "")
    client_secret = tk.StringVar(value=data.get("client_secret") or "")
    wow_path = tk.StringVar(value=data.get("wow_path") or "")
    autostart = tk.BooleanVar(value=bool(data.get("autostart")))
    cap = tk.StringVar(value=str(data.get("points_cap_per_hour") or 1000))

    tk.Label(root, text="Warcraft Logs client ID").grid(row=0, column=0, sticky="w", padx=8, pady=4)
    tk.Entry(root, textvariable=client_id, width=48).grid(row=0, column=1, padx=8, pady=4)
    tk.Label(root, text="Warcraft Logs client secret").grid(row=1, column=0, sticky="w", padx=8, pady=4)
    tk.Entry(root, textvariable=client_secret, width=48, show="*").grid(row=1, column=1, padx=8, pady=4)
    tk.Label(root, text="Forever folder").grid(row=2, column=0, sticky="w", padx=8, pady=4)
    path_row = tk.Frame(root)
    path_row.grid(row=2, column=1, sticky="we", padx=8, pady=4)
    tk.Entry(path_row, textvariable=wow_path, width=40).pack(side="left")

    def browse():
        chosen = filedialog.askdirectory(title="Select the _forever_ folder")
        if chosen:
            wow_path.set(chosen)

    tk.Button(path_row, text="Browse", command=browse).pack(side="left", padx=4)
    tk.Checkbutton(root, text="Start with Windows", variable=autostart).grid(row=3, column=1, sticky="w", padx=8)
    tk.Label(root, text="Point cap per hour").grid(row=4, column=0, sticky="w", padx=8, pady=4)
    tk.Entry(root, textvariable=cap, width=12).grid(row=4, column=1, sticky="w", padx=8, pady=4)
    tk.Label(
        root,
        text="Create a free API client at https://www.warcraftlogs.com/api/clients/",
        fg="#333333",
    ).grid(row=5, column=0, columnspan=2, sticky="w", padx=8, pady=4)

    result = {"saved": False}

    def save():
        if not client_id.get().strip() or not client_secret.get().strip():
            messagebox.showerror("Forever LFG Parses", "Client ID and secret are required.")
            return
        data["client_id"] = client_id.get().strip()
        data["client_secret"] = client_secret.get().strip()
        data["wow_path"] = wow_path.get().strip()
        data["autostart"] = bool(autostart.get())
        try:
            data["points_cap_per_hour"] = max(1, int(cap.get().strip() or "1000"))
        except ValueError:
            messagebox.showerror("Forever LFG Parses", "Point cap must be a number.")
            return
        save_config(data)
        set_autostart(data["autostart"])
        result["saved"] = True
        root.destroy()

    tk.Button(root, text="Save", command=save).grid(row=6, column=1, sticky="e", padx=8, pady=8)
    root.mainloop()
    return load_config()
