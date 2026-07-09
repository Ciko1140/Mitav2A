import re
import asyncio
import subprocess
import tempfile
from pathlib import Path

import edge_tts


VOICE = "id-ID-GadisNeural"
RATE = "+10%"
VOLUME = "+0%"
PITCH = "+15Hz"


def extract_reply_text(raw_text):
    if raw_text is None:
        return ""

    text = str(raw_text)

    if "Balasan:" in text:
        text = text.split("Balasan:", 1)[1]

    text = re.sub(r"\[emosi:.*?\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[ekspresi:.*?\]", "", text, flags=re.IGNORECASE)

    return text.strip()


def clean_text_for_tts(text):
    text = extract_reply_text(text)

    text = re.sub(
        r"```.*?```",
        "Ada bagian kode yang Mita tampilkan di layar.",
        text,
        flags=re.DOTALL
    )

    # Hapus emoji/simbol berat agar TTS tidak aneh
    text = re.sub(r"[^\w\s.,!?;:()\-/'\"%+=]", "", text, flags=re.UNICODE)

    text = re.sub(r"\s+", " ", text).strip()

    return text


async def create_audio(text, output_path):
    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate=RATE,
        volume=VOLUME,
        pitch=PITCH
    )
    await communicate.save(output_path)


def play_audio(file_path):
    command = f"""
Add-Type -AssemblyName presentationCore
$player = New-Object System.Windows.Media.MediaPlayer
$player.Open([uri]"{file_path}")
$player.Play()
Start-Sleep -Milliseconds 500
while ($player.NaturalDuration.HasTimeSpan -and $player.Position.TotalMilliseconds -lt $player.NaturalDuration.TimeSpan.TotalMilliseconds) {{
    Start-Sleep -Milliseconds 100
}}
$player.Close()
"""

    subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def speak(raw_text):
    text = clean_text_for_tts(raw_text)

    if not text:
        return

    if len(text) > 900:
        text = text[:900] + ". Jawabannya masih panjang, lanjutannya bisa ciko baca di layar ya."

    temp_dir = Path(tempfile.gettempdir())
    output_path = temp_dir / "mita_tts_output.mp3"

    asyncio.run(create_audio(text, str(output_path)))
    play_audio(str(output_path))