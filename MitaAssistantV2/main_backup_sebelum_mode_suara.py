import json
from pathlib import Path
from datetime import datetime

from config import (
    LMSTUDIO_BASE_URL,
    MODEL_NAME,
    SYSTEM_PROMPT_PATH,
    MEMORY_PATH,
    CHAT_HISTORY_PATH,
    MAX_HISTORY_MESSAGES
)

from ai.lmstudio_client import ask_lmstudio
from tools.app_launcher import open_shortcut, list_shortcuts
from voice.tts import speak
from voice.stt import listen_and_transcribe


TTS_ACTIVE = True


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


def normalize_memory(memory):
    if not isinstance(memory, dict):
        memory = {}

    if "catatan_tambahan" not in memory:
        memory["catatan_tambahan"] = []

    if not isinstance(memory["catatan_tambahan"], list):
        memory["catatan_tambahan"] = []

    return memory


def remember_note(note):
    memory = load_json(MEMORY_PATH, {})
    memory = normalize_memory(memory)

    note = note.strip()

    if not note:
        return make_reply(
            "bingung",
            "confused",
            "Ciko mau Mita ingat apa? Tulis begini ya: ingat: isi yang mau diingat."
        )

    memory["catatan_tambahan"].append({
        "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "isi": note
    })

    save_json(MEMORY_PATH, memory)

    return make_reply("senang", "smile", f"Siap ciko, Mita ingat: {note}")


def show_memory():
    memory = load_json(MEMORY_PATH, {})
    memory = normalize_memory(memory)

    memory_text = json.dumps(memory, ensure_ascii=False, indent=2)

    return make_reply(
        "serius",
        "serious",
        "Ini memory yang Mita punya sekarang:\n\n" + memory_text
    )


def clear_history():
    save_json(CHAT_HISTORY_PATH, [])
    return make_reply(
        "senang",
        "smile",
        "Chat history sudah Mita hapus, ciko. Kita mulai obrolan baru yang bersih~"
    )


def build_messages(user_input):
    system_prompt = read_text(SYSTEM_PROMPT_PATH)
    memory = load_json(MEMORY_PATH, {})
    memory = normalize_memory(memory)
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


def make_reply(emotion, expression, text):
    return (
        f"[emosi: {emotion}]\n"
        f"[ekspresi: {expression}]\n"
        "Balasan:\n"
        f"{text}"
    )


def handle_local_command(user_input):
    global TTS_ACTIVE

    text = user_input.strip()
    lower_text = text.lower()

    if lower_text in ["dengar", "listen", "mic"]:
        return "__STT_LISTEN__"

    if lower_text.startswith("ingat:"):
        note = text.split(":", 1)[1].strip()
        return remember_note(note)

    if lower_text in ["lihat memory", "lihat memori"]:
        return show_memory()

    if lower_text in ["hapus history", "hapus chat"]:
        return clear_history()

    if lower_text in ["lihat aplikasi", "lihat app"]:
        return list_shortcuts()

    if lower_text.startswith("buka "):
        target = text[5:].strip()
        return open_shortcut(target)

    if lower_text.startswith("jalankan "):
        target = text[9:].strip()
        return open_shortcut(target)

    if lower_text.startswith("open "):
        target = text[5:].strip()
        return open_shortcut(target)

    if lower_text in ["suara on", "tts on", "voice on"]:
        TTS_ACTIVE = True
        return make_reply("senang", "smile", "Suara Mita sudah aktif, ciko~")

    if lower_text in ["suara off", "tts off", "voice off"]:
        TTS_ACTIVE = False
        return make_reply("netral", "normal", "Oke ciko, suara Mita dimatikan dulu.")

    if lower_text in ["tes suara", "test suara", "tts test"]:
        return make_reply(
            "senang",
            "smile",
            "Halo ciko, ini tes suara Mita. Kalau kamu mendengar ini, berarti TTS sudah berhasil."
        )

    return None


def should_speak_for_command(user_input):
    lower_text = user_input.strip().lower()

    if lower_text in ["lihat memory", "lihat memori", "lihat aplikasi", "lihat app"]:
        return False

    if lower_text in ["suara off", "tts off", "voice off"]:
        return False

    return True


def maybe_speak(reply, user_input=None):
    if not TTS_ACTIVE:
        return

    if user_input is not None and not should_speak_for_command(user_input):
        return

    speak(reply)


def process_user_message(user_input):
    local_reply = handle_local_command(user_input)

    if local_reply is not None and local_reply != "__STT_LISTEN__":
        print("\nMita:")
        print(local_reply)
        save_chat(user_input, local_reply)
        maybe_speak(local_reply, user_input=user_input)
        return

    messages = build_messages(user_input)

    reply = ask_lmstudio(
        base_url=LMSTUDIO_BASE_URL,
        model_name=MODEL_NAME,
        messages=messages
    )

    print("\nMita:")
    print(reply)

    save_chat(user_input, reply)
    maybe_speak(reply, user_input=user_input)


def main():
    print("Mita sudah aktif, ciko.")
    print("Ketik 'keluar' untuk berhenti.")
    print("Command memory dan tools:")
    print("- ingat: isi yang mau diingat")
    print("- lihat memory")
    print("- hapus history")
    print("- lihat aplikasi")
    print("- buka nama_aplikasi")
    print("Command suara:")
    print("- tes suara")
    print("- suara on")
    print("- suara off")
    print("- dengar")
    print("-" * 50)

    while True:
        user_input = input("\nKamu: ").strip()

        if user_input.lower() in ["keluar", "exit", "quit"]:
            goodbye = "Sampai nanti, ciko. Jangan lupa istirahat ya."
            print("\nMita:", goodbye)
            if TTS_ACTIVE:
                speak(goodbye)
            break

        if not user_input:
            continue

        local_reply = handle_local_command(user_input)

        if local_reply == "__STT_LISTEN__":
            spoken_text = listen_and_transcribe()

            if not spoken_text:
                no_voice_reply = make_reply(
                    "bingung",
                    "confused",
                    "Hmm, Mita belum menangkap suara yang jelas, ciko. Coba bicara lebih dekat ke mic."
                )
                print("\nMita:")
                print(no_voice_reply)
                maybe_speak(no_voice_reply, user_input=user_input)
                continue

            print(f"\n[Suara kamu terdeteksi]: {spoken_text}")

            voice_input_for_mita = (
                "Ini adalah hasil transkripsi suara Rizqi dari microphone. "
                "Jawablah seolah-olah kamu benar-benar mendengar suara Rizqi, "
                "jangan bilang ini lewat tulisan.\n\n"
                f"Ucapan Rizqi: {spoken_text}"
            )

            process_user_message(voice_input_for_mita)
            continue
        
        if local_reply is not None:
            print("\nMita:")
            print(local_reply)
            save_chat(user_input, local_reply)
            maybe_speak(local_reply, user_input=user_input)
            continue

        process_user_message(user_input)


if __name__ == "__main__":
    main()