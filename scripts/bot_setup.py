"""Local-only token entry. Do not paste tokens in chat or command history."""

import json
import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from urllib.request import urlopen


def main():
    path = Path(".local/token")
    path.parent.mkdir(exist_ok=True)
    ui = tk.Tk()
    ui.title("PaniKaaval · Connect Telegram")
    frame = ttk.Frame(ui, padding=25)
    frame.pack()
    ttk.Label(
        frame, text="Connect your Telegram bot", font=("Segoe UI", 16, "bold")
    ).pack(anchor="w")
    ttk.Label(
        frame,
        text="Paste the new token from @BotFather below.\nVerified with Telegram and saved only in this project's ignored .local folder.",
        padding=(0, 14),
    ).pack(anchor="w")
    field = ttk.Entry(frame, show="•", width=62)
    field.pack(fill="x")
    result = tk.StringVar()
    ttk.Label(frame, textvariable=result, padding=(0, 12)).pack(anchor="w")

    def save():
        token = field.get().strip()
        if not re.fullmatch(r"\d+:[\w-]{25,}", token):
            result.set("Please paste only the token from BotFather.")
            return
        try:
            with urlopen(
                "https://api.telegram.org/bot" + token + "/getMe", timeout=8
            ) as r:
                name = json.load(r)["result"]["username"]
            path.write_text(token, encoding="utf8")
            field.delete(0, "end")
            result.set("Connected @" + name + ". You may close this window.")
            ui.after(4000, ui.destroy)
        except Exception:
            result.set("Could not verify. Check the token and Internet, then retry.")

    ttk.Button(frame, text="Verify and save locally", command=save).pack(anchor="e")
    field.focus_set()
    ui.mainloop()


if __name__ == "__main__":
    main()
