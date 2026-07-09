# Ringkasan Proyek MitaAssistantV2

MitaAssistantV2 adalah AI companion lokal milik Rizqi.

## File utama

### main.py
File utama yang menjalankan Mita.
Fungsinya:
- menerima input ketik dari user
- menjalankan command lokal
- mengatur memory
- mengatur mode cepat dan mode belajar
- menjalankan command dengar
- menjalankan mode suara terus-menerus
- mengirim pesan ke LM Studio
- menyimpan chat history
- memanggil TTS agar Mita bisa berbicara

### config.py
File konfigurasi utama.
Isinya:
- alamat LM Studio
- nama model AI
- path system prompt
- path memory
- path chat history
- jumlah history yang dipakai
- device microphone
- durasi rekam suara
- sample rate
- ukuran model Whisper
- path folder knowledge

### ai/lmstudio_client.py
File untuk mengirim request ke LM Studio local server.
Fungsinya memanggil model Qwen dan mengambil jawaban dari AI.

### voice/stt.py
File untuk speech-to-text.
Fungsinya:
- merekam suara dari microphone
- menyimpan audio sementara ke file WAV
- memakai faster-whisper untuk mengubah suara menjadi teks

### voice/tts.py
File untuk text-to-speech.
Proyek ini memakai Edge TTS, bukan Piper dan bukan Tortoise-TTS.
Voice yang dipakai adalah id-ID-GadisNeural.
Fungsinya:
- mengambil bagian setelah "Balasan:"
- membersihkan format [emosi] dan [ekspresi]
- membersihkan emoji atau simbol berat
- membuat audio suara Mita
- memutar suara Mita

### tools/app_launcher.py
File untuk membuka aplikasi, folder, file, atau game.
Command yang berhubungan:
- lihat aplikasi
- buka nama_aplikasi
- jalankan nama_aplikasi
- open nama_aplikasi

### rag/knowledge_reader.py
File untuk RAG sederhana.
Fungsinya:
- membaca file di folder knowledge
- mencari knowledge berdasarkan kata kunci
- mengambil potongan knowledge yang relevan
- memasukkan knowledge ke prompt Mita

## Mode cepat dan mode belajar

### Mode cepat
Dipakai untuk ngobrol santai dan voice chat.
Jawaban dibuat lebih pendek, natural, dan responsif.

### Mode belajar
Dipakai untuk tugas kuliah, coding, debugging, dan penjelasan konsep.
Jawaban dibuat lebih detail, bertahap, dan mudah dipahami.

Mode cepat dan mode belajar diatur oleh variabel CURRENT_MODE.
Command "mode suara" tidak mengubah CURRENT_MODE.
Command "mode suara" hanya mengaktifkan voice_conversation_loop.

## Mode suara

Mode suara membuat Mita terus mendengarkan microphone.

Alurnya:
1. User mengetik "mode suara"
2. main.py menjalankan voice_conversation_loop()
3. stt.py merekam suara dari microphone
4. faster-whisper mengubah suara menjadi teks
5. main.py mengirim teks hasil suara ke LM Studio
6. LM Studio membuat jawaban Mita
7. tts.py membacakan jawaban Mita dengan Edge TTS
8. Loop kembali mendengarkan suara

Untuk keluar dari mode suara, user bisa menekan Ctrl+C atau mengucapkan kata stop yang dikenali seperti berhenti, stop, cukup, atau sudah.

## RAG / Knowledge

Folder knowledge digunakan agar Mita bisa membaca catatan, dokumentasi, dan file proyek.
Ini membuat Mita terasa bisa belajar tanpa training ulang model.