import json
from pathlib import Path

from config import (
    LMSTUDIO_BASE_URL,
    MODEL_NAME,
    SYSTEM_PROMPT_PATH,
    MEMORY_PATH,
    CHAT_HISTORY_PATH,
    MAX_HISTORY_MESSAGES
)

from ai.lmstudio_client import ask_lmstudio


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def load_json(path, default):
    file_path = Path(path)

    if not file_path.exists():
        save_json(path, default)
        return default

    try:
        text = file_path.read_text(encoding="utf-8").strip()
        if not text:
            return default
        return json.loads(text)
    except Exception:
        return default


def save_json(path, data):
    Path(path).write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def build_messages(user_input):
    system_prompt = read_text(SYSTEM_PROMPT_PATH)
    memory = load_json(MEMORY_PATH, {})
    history = load_json(CHAT_HISTORY_PATH, [])

    memory_text = json.dumps(memory, ensure_ascii=False, indent=2)

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "system",
            "content": f"Memory pribadi Rizqi yang boleh kamu gunakan:\n{memory_text}"
        }
    ]

    recent_history = history[-MAX_HISTORY_MESSAGES:]
    messages.extend(recent_history)

    messages.append({
        "role": "user",
        "content": user_input
    })

    return messages


def save_chat(user_input, assistant_reply):
    history = load_json(CHAT_HISTORY_PATH, [])

    history.append({
        "role": "user",
        "content": user_input
    })

    history.append({
        "role": "assistant",
        "content": assistant_reply
    })

    save_json(CHAT_HISTORY_PATH, history)


def main():
    print("Mita sudah aktif, ciko.")
    print("Ketik 'keluar' untuk berhenti.")
    print("-" * 50)

    while True:
        user_input = input("\nKamu: ").strip()

        if user_input.lower() in ["keluar", "exit", "quit"]:
            print("\nMita: Sampai nanti, ciko. Jangan lupa istirahat ya.")
            break

        if not user_input:
            continue

        messages = build_messages(user_input)

        reply = ask_lmstudio(
            base_url=LMSTUDIO_BASE_URL,
            model_name=MODEL_NAME,
            messages=messages
        )

        print("\nMita:")
        print(reply)

        save_chat(user_input, reply)


if __name__ == "__main__":
    main()
