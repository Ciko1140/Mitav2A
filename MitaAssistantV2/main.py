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
from rag.knowledge_reader import (
    list_knowledge_files,
    read_knowledge_file,
    get_relevant_knowledge,
)
from rag.project_sync import sync_project_to_knowledge


TTS_ACTIVE = True
CURRENT_MODE = "cepat"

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
    knowledge_text = get_relevant_knowledge(user_input)

    combined_system = (
        system_prompt
        + "\n\n"
        + get_mode_instruction()
        + "\n\nMemory pribadi Rizqi yang boleh kamu gunakan:\n"
        + memory_text
    )

    if knowledge_text:
        combined_system += (
            "\n\nKnowledge lokal yang relevan dari folder knowledge/:\n"
            + knowledge_text
            + "\n\nGunakan knowledge ini jika relevan. "
            "Jika knowledge tidak cukup, bilang dengan jujur."
        )

    messages = [
        {
            "role": "system",
            "content": combined_system
        }
    ]

    recent_history = history[-MAX_HISTORY_MESSAGES:]

    safe_history = []
    for item in recent_history:
        if isinstance(item, dict) and item.get("role") in ["user", "assistant"]:
            safe_history.append(item)

    messages.extend(safe_history)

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
    global TTS_ACTIVE, CURRENT_MODE

    text = user_input.strip()
    lower_text = text.lower()

    if lower_text in ["sync project", "update project knowledge", "update knowledge project"]:
        result = sync_project_to_knowledge()
        return make_reply(
            "senang",
            "smile",
            result
        )


    if lower_text in ["lihat knowledge", "lihat pengetahuan", "lihat rag"]:
        files = list_knowledge_files()

        if not files:
            return make_reply(
                "bingung",
                "confused",
                "Folder knowledge masih kosong, ciko. Coba isi dulu dengan file .txt atau .md."
            )

        lines = []

        knowledge_root = Path("knowledge")

        for file_path in files:
            try:
                display_name = str(file_path.relative_to(knowledge_root))
            except ValueError:
                display_name = file_path.name

            lines.append(f"- {display_name}")

        return make_reply(
            "serius",
            "serious",
            "Ini file knowledge yang Mita temukan:\n\n" + "\n".join(lines)
        )

    if lower_text.startswith("baca knowledge "):
        file_name = text[len("baca knowledge "):].strip()
        content = read_knowledge_file(file_name)

        if not content:
            return make_reply(
                "bingung",
                "confused",
                f"Mita belum menemukan file knowledge bernama: {file_name}"
            )

        return make_reply(
            "serius",
            "serious",
            "Isi knowledge yang Mita baca:\n\n" + content
        )

    if lower_text.startswith("cari knowledge "):
        query = text[len("cari knowledge "):].strip()
        result = get_relevant_knowledge(query)

        if not result:
            return make_reply(
                "bingung",
                "confused",
                "Mita belum menemukan knowledge yang cocok dengan pertanyaan itu, ciko."
            )

        return make_reply(
            "serius",
            "serious",
            "Knowledge yang paling relevan:\n\n" + result
        )

    if lower_text.startswith("jelaskan knowledge "):
        query = text[len("jelaskan knowledge "):].strip()
        return "__RAG_EXPLAIN__:" + query

    if lower_text.startswith("jelaskan fungsi "):
        function_name = text[len("jelaskan fungsi "):].strip()
        return "__RAG_EXPLAIN__:fungsi " + function_name

    if lower_text.startswith("jelaskan file "):
        file_name = text[len("jelaskan file "):].strip()
        return "__RAG_EXPLAIN__:file " + file_name

    natural_rag_query = infer_natural_rag_query(text)
    if natural_rag_query:
        return "__RAG_EXPLAIN__:" + natural_rag_query

    if lower_text in ["mode cepat", "cepat"]:
        CURRENT_MODE = "cepat"
        return make_reply(
            "senang",
            "smile",
            "Mode cepat aktif, ciko. Mita akan jawab lebih singkat, natural, dan responsif."
        )

    if lower_text in ["mode belajar", "mode coding", "belajar", "coding"]:
        CURRENT_MODE = "belajar"
        return make_reply(
            "serius",
            "serious",
            "Mode belajar aktif, ciko. Mita akan jawab lebih teliti dan detail untuk tugas atau coding."
        )
    
    if lower_text in ["lihat mode", "mode sekarang", "status mode"]:
        return make_reply(
            "serius",
            "serious",
            f"Mode Mita sekarang: {CURRENT_MODE}"
        )

    if lower_text in ["dengar", "listen", "mic"]:
        return "__STT_LISTEN__"

    if lower_text in ["mode suara", "voice mode", "ngobrol suara"]:
        return "__VOICE_MODE__"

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


def get_mode_instruction():
    if CURRENT_MODE == "cepat":
        return (
            "Mode saat ini: MODE CEPAT. "
            "Jawab singkat, natural, langsung ke inti, cocok untuk voice chat. "
            "Jangan terlalu panjang kecuali user meminta detail."
        )

    if CURRENT_MODE == "belajar":
        return (
            "Mode saat ini: MODE BELAJAR. "
            "Jawab lebih teliti, bertahap, mudah dipahami pemula, dan beri contoh jika perlu. "
            "Cocok untuk tugas kuliah, coding, debugging, algoritma, basis data, sistem operasi, dan AI."
        )

    return "Mode saat ini: normal."


def get_generation_settings():
    if CURRENT_MODE == "cepat":
        return {
            "temperature": 0.7,
            "max_tokens": 1400
        }

    if CURRENT_MODE == "belajar":
        return {
            "temperature": 0.5,
            "max_tokens": 2200
        }

    return {
        "temperature": 0.7,
        "max_tokens": 1800
    }

def make_voice_input_for_mita(spoken_text):
    return (
        "/no_think\n"
        "JANGAN membuat Thinking Process, reasoning, analisis, atau langkah berpikir. "
        "Jawab langsung sebagai Mita saja.\n"
        "Format wajib:\n"
        "[emosi: senang/serius/jahil/bingung/sedih/khawatir]\n"
        "[ekspresi: normal/smile/serious/teasing/confused/sad/soft]\n"
        "Balasan:\n"
        "jawaban singkat dan natural.\n\n"
        "Ini berasal dari suara Rizqi lewat microphone. "
        "Jawablah seolah-olah kamu benar-benar mendengar suara Rizqi.\n\n"
        f"Ucapan Rizqi: {spoken_text}"
    )


def ask_mita_from_voice(spoken_text):
    voice_input_for_mita = make_voice_input_for_mita(spoken_text)

    messages = build_messages(voice_input_for_mita)

    reply = ask_lmstudio(
        base_url=LMSTUDIO_BASE_URL,
        model_name=MODEL_NAME,
        messages=messages
    )

    print("\nMita:")
    print(reply)

    save_chat(f"[VOICE] {spoken_text}", reply)
    maybe_speak(reply, user_input=spoken_text)




def infer_natural_rag_query(user_input):
    original_text = user_input.strip()
    text = original_text
    lower_text = text.lower()

    prefixes = [
        "mita, ",
        "mita ",
        "hey mita, ",
        "hei mita, ",
        "halo mita, ",
        "halo mita "
    ]

    for prefix in prefixes:
        if lower_text.startswith(prefix):
            text = text[len(prefix):].strip()
            lower_text = text.lower()
            break

    project_triggers = [
        "di project",
        "di proyek",
        "dalam project",
        "dalam proyek",
        "project kamu",
        "proyek kamu",
        "projectmu",
        "proyekmu",
        "berdasarkan knowledge",
        "berdasarkan project",
        "berdasarkan proyek",
        "source code",
        "kode kamu",
        "sistem kamu"
    ]

    explain_triggers = [
        "jelaskan",
        "terangkan",
        "gimana",
        "bagaimana",
        "cara kerja",
        "alur",
        "buat apa",
        "untuk apa",
        "fungsi",
        "apa itu",
        "kenapa"
    ]

    has_project_context = any(trigger in lower_text for trigger in project_triggers)
    has_explain_context = any(trigger in lower_text for trigger in explain_triggers)

    if "mode suara" in lower_text and has_explain_context:
        return "voice_conversation_loop mode suara"

    if "voice_conversation_loop" in lower_text:
        return "fungsi voice_conversation_loop"

    if "ask_mita_from_voice" in lower_text:
        return "fungsi ask_mita_from_voice"

    if "get_relevant_knowledge" in lower_text:
        return "fungsi get_relevant_knowledge"

    if "sync project" in lower_text or "project sync" in lower_text or "project_sync" in lower_text:
        return "fungsi sync_project_to_knowledge"

    if "edge tts" in lower_text:
        return "Edge TTS voice/tts.py"

    if "tts" in lower_text and has_explain_context:
        return "voice/tts.py Edge TTS"

    if "stt" in lower_text and has_explain_context:
        return "voice/stt.py speech to text microphone"

    if ("mic" in lower_text or "microphone" in lower_text or "mikrofon" in lower_text) and has_explain_context:
        return "voice/stt.py microphone config.py MIC_DEVICE_ID"

    if ("rag" in lower_text or "knowledge" in lower_text) and has_explain_context:
        return "rag/knowledge_reader.py get_relevant_knowledge"

    if lower_text.startswith("file ") and has_explain_context:
        file_name = text[5:].strip(" ?.!:")
        return "file " + file_name

    if "file " in lower_text and has_explain_context:
        idx = lower_text.find("file ")
        file_name = text[idx + 5:].strip(" ?.!:")
        return "file " + file_name

    if "fungsi " in lower_text and has_explain_context:
        idx = lower_text.find("fungsi ")
        function_name = text[idx + len("fungsi "):].strip(" ?.!:")

        if function_name:
            return "fungsi " + function_name

    if has_project_context and has_explain_context:
        return text

    return None

def explain_from_knowledge(query):
    query = query.strip()

    if not query:
        reply = make_reply(
            "bingung",
            "confused",
            "Ciko mau Mita jelaskan knowledge tentang apa?"
        )
        print("\nMita:")
        print(reply)
        maybe_speak(reply, user_input="jelaskan knowledge")
        return

    knowledge_text = ""

    # Kalau command-nya "jelaskan file ...", coba baca file langsung dulu.
    if query.lower().startswith("file "):
        file_name = query[5:].strip()

        knowledge_text = read_knowledge_file(file_name)

        if not knowledge_text:
            knowledge_text = read_knowledge_file(file_name.replace("/", "\\"))

        if not knowledge_text:
            knowledge_text = read_knowledge_file(file_name.replace("\\", "/"))

    # Kalau bukan file langsung, pakai pencarian RAG biasa.
    if not knowledge_text:
        knowledge_text = get_relevant_knowledge(query)

    if not knowledge_text:
        reply = make_reply(
            "bingung",
            "confused",
            "Mita belum menemukan knowledge yang cocok untuk dijelaskan, ciko."
        )
        print("\nMita:")
        print(reply)
        save_chat(f"[RAG_EXPLAIN] {query}", reply)
        maybe_speak(reply, user_input="jelaskan knowledge")
        return

    system_prompt = read_text(SYSTEM_PROMPT_PATH)
    memory = load_json(MEMORY_PATH, {})
    memory = normalize_memory(memory)
    memory_text = json.dumps(memory, ensure_ascii=False, indent=2)

    combined_system = (
        system_prompt
        + "\n\n"
        + get_mode_instruction()
        + "\n\nMemory pribadi Rizqi yang boleh kamu gunakan:\n"
        + memory_text
    )

    user_prompt = (
        "/no_think\n"
        "Rizqi meminta Mita menjelaskan knowledge lokal berikut. "
        "Jangan hanya menyalin kode mentah. Jelaskan dengan bahasa Indonesia yang mudah dipahami. "
        "Kalau ada kode, jelaskan fungsi dan alurnya. "
        "Jika knowledge tidak cukup, bilang dengan jujur.\n\n"
        f"Topik yang diminta Rizqi: {query}\n\n"
        "Knowledge lokal yang ditemukan:\n"
        f"{knowledge_text}\n\n"
        "Tugas Mita: jelaskan isi knowledge itu dengan rapi, jelas, dan sesuai mode saat ini."
    )

    messages = [
        {
            "role": "system",
            "content": combined_system
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    settings = get_generation_settings()

    reply = ask_lmstudio(
        base_url=LMSTUDIO_BASE_URL,
        model_name=MODEL_NAME,
        messages=messages,
        temperature=settings["temperature"],
        max_tokens=settings["max_tokens"]
    )

    print("\nMita:")
    print(reply)

    save_chat(f"[RAG_EXPLAIN] {query}", reply)
    maybe_speak(reply, user_input="jelaskan knowledge")

def is_stop_voice_mode(spoken_text):
    text = spoken_text.lower().strip()

    # Bersihkan tanda baca ringan
    for ch in ".,!?;:()[]{}\"'":
        text = text.replace(ch, " ")

    words = text.split()

    # Kata yang sering keluar dari Whisper saat kamu bilang "berhenti"
    stop_words = {
        "berhenti",
        "berenti",
        "brenti",
        "perhenti",
        "perhanti",
        "perhati",
        "stop",
        "setop",
        "cukup",
        "sudah"
    }

    if any(word in stop_words for word in words):
        return True

    stop_phrases = [
        "keluar mode suara",
        "matikan mode suara",
        "cukup mita",
        "sudah mita",
        "stop mita",
        "berhenti mita"
    ]

    return any(phrase in text for phrase in stop_phrases)

def voice_conversation_loop():
    start_reply = make_reply(
        "senang",
        "smile",
        "Mode suara aktif, ciko. Sekarang Mita akan mendengarkan kamu terus. Tekan Ctrl+C kalau mau keluar dari mode suara."
    )

    print("\nMita:")
    print(start_reply)
    maybe_speak(start_reply, user_input="mode suara")

    try:
        while True:
            spoken_text = listen_and_transcribe()

            if not spoken_text:
                no_voice_reply = make_reply(
                    "bingung",
                    "confused",
                    "Mita belum menangkap suara yang jelas, ciko. Coba ulangi pelan-pelan ya."
                )
                print("\nMita:")
                print(no_voice_reply)
                maybe_speak(no_voice_reply, user_input="mode suara")
                continue

            print(f"\n[Suara kamu terdeteksi]: {spoken_text}")

            if is_stop_voice_mode(spoken_text):
                stop_reply = make_reply(
                    "senang",
                    "smile",
                    "Oke ciko, mode suara Mita matikan dulu. Kalau mau ngobrol suara lagi, ketik mode suara ya."
                )
                print("\nMita:")
                print(stop_reply)
                maybe_speak(stop_reply, user_input="mode suara")
                break

            ask_mita_from_voice(spoken_text)

    except KeyboardInterrupt:
        stop_reply = make_reply(
            "senang",
            "smile",
            "Oke ciko, mode suara Mita matikan dulu."
        )
        print("\n\nMita:")
        print(stop_reply)
        maybe_speak(stop_reply, user_input="mode suara")
        return

def process_user_message(user_input):
    local_reply = handle_local_command(user_input)

    if isinstance(local_reply, str) and local_reply.startswith("__RAG_EXPLAIN__:"):
        query = local_reply.split(":", 1)[1].strip()
        explain_from_knowledge(query)
        return

    if local_reply is not None and local_reply not in ["__STT_LISTEN__", "__VOICE_MODE__"]:
        print("\nMita:")
        print(local_reply)
        save_chat(user_input, local_reply)
        maybe_speak(local_reply, user_input=user_input)
        return

    messages = build_messages(user_input)
    settings = get_generation_settings()

    reply = ask_lmstudio(
        base_url=LMSTUDIO_BASE_URL,
        model_name=MODEL_NAME,
        messages=messages,
        temperature=settings["temperature"],
        max_tokens=settings["max_tokens"]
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
    print("- lihat knowledge")
    print("- baca knowledge nama_file.txt")
    print("- cari knowledge kata_kunci")
    print("- sync project")
    print("- jelaskan knowledge kata_kunci")
    print("- jelaskan fungsi nama_fungsi")
    print("- jelaskan file path_file")
    print("- bisa juga tanya natural: Mita, file stt itu buat apa?")
    print("Command suara:")
    print("- tes suara")
    print("- suara on")
    print("- suara off")
    print("- dengar")
    print("- mode suara")
    print("- mode cepat")
    print("- mode belajar")
    print("- lihat mode")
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

        if local_reply == "__VOICE_MODE__":
            voice_conversation_loop()
            continue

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

            ask_mita_from_voice(spoken_text)
            continue
        if isinstance(local_reply, str) and local_reply.startswith("__RAG_EXPLAIN__:"):
            query = local_reply.split(":", 1)[1].strip()
            explain_from_knowledge(query)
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