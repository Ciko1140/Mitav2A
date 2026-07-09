import json
import os
import subprocess
from pathlib import Path


SHORTCUTS_PATH = Path("tools/app_shortcuts.json")


def load_shortcuts():
    if not SHORTCUTS_PATH.exists():
        return {}

    try:
        text = SHORTCUTS_PATH.read_text(encoding="utf-8").strip()
        if not text:
            return {}
        return json.loads(text)
    except Exception:
        return {}


def normalize_name(name):
    return name.strip().lower()


def list_shortcuts():
    shortcuts = load_shortcuts()

    if not shortcuts:
        return (
            "[emosi: bingung]\n"
            "[ekspresi: confused]\n"
            "Balasan:\n"
            "Belum ada daftar aplikasi yang bisa Mita buka, ciko."
        )

    lines = []
    for key, value in shortcuts.items():
        desc = value.get("description", "Tanpa deskripsi")
        lines.append(f"- {key}: {desc}")

    return (
        "[emosi: serius]\n"
        "[ekspresi: serious]\n"
        "Balasan:\n"
        "Ini daftar aplikasi/folder/game yang bisa Mita buka sekarang:\n\n"
        + "\n".join(lines)
    )


def open_shortcut(name):
    shortcuts = load_shortcuts()
    key = normalize_name(name)

    if key not in shortcuts:
        available = ", ".join(shortcuts.keys()) if shortcuts else "belum ada"
        return (
            "[emosi: bingung]\n"
            "[ekspresi: confused]\n"
            "Balasan:\n"
            f"Hmm, Mita belum punya shortcut untuk '{name}', ciko.\n"
            f"Yang tersedia sekarang: {available}"
        )

    item = shortcuts[key]
    item_type = item.get("type", "app")
    raw_path = item.get("path", "")

    if not raw_path:
        return (
            "[emosi: bingung]\n"
            "[ekspresi: confused]\n"
            "Balasan:\n"
            f"Shortcut '{name}' belum punya path, ciko."
        )

    path = os.path.expandvars(raw_path)

    try:
        if item_type == "url":
            os.startfile(path)

        elif item_type in ["app", "folder", "file"]:
            # Kalau path adalah exe bawaan Windows seperti notepad.exe / calc.exe
            if path.lower().endswith(".exe") and "\\" not in path and "/" not in path:
                subprocess.Popen(path, shell=True)
            else:
                if not Path(path).exists():
                    return (
                        "[emosi: bingung]\n"
                        "[ekspresi: confused]\n"
                        "Balasan:\n"
                        f"Mita nemu shortcut '{name}', tapi path-nya tidak ketemu:\n{path}\n\n"
                        "Mungkin lokasinya beda di laptop ciko."
                    )

                os.startfile(path)

        else:
            return (
                "[emosi: bingung]\n"
                "[ekspresi: confused]\n"
                "Balasan:\n"
                f"Tipe shortcut '{item_type}' belum Mita kenal, ciko."
            )

        return (
            "[emosi: senang]\n"
            "[ekspresi: smile]\n"
            "Balasan:\n"
            f"Siap ciko, Mita bukakan: {name}"
        )

    except Exception as e:
        return (
            "[emosi: khawatir]\n"
            "[ekspresi: soft]\n"
            "Balasan:\n"
            f"Mita gagal membuka '{name}', ciko.\nError: {e}"
        )