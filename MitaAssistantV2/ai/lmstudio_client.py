import requests
import json


def ask_lmstudio(base_url, model_name, messages, temperature=0.75, max_tokens=1800):
    url = f"{base_url}/chat/completions"

    payload = {
        "model": model_name,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False
    }

    try:
        response = requests.post(url, json=payload, timeout=120)

       # print("\n[DEBUG] Status Code:", response.status_code)

        if response.status_code != 200:
            print("\n[DEBUG] Error dari LM Studio:")
            print(response.text)

            return (
                "[emosi: bingung]\n"
                "[ekspresi: confused]\n"
                "Balasan:\n"
                "LM Studio menolak request-ku, ciko. Biasanya karena nama model di config.py tidak cocok atau model belum di-load di server."
            )

        data = response.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

        if content is None or content.strip() == "":
            print("\n[DEBUG] Respons LM Studio kosong. Raw response:")
            print(json.dumps(data, ensure_ascii=False, indent=2))

            return (
                "[emosi: bingung]\n"
                "[ekspresi: confused]\n"
                "Balasan:\n"
                "Aku menerima respons kosong dari LM Studio, ciko. Modelnya tersambung, tapi tidak mengirim isi jawaban."
            )

        return content

    except requests.exceptions.ConnectionError:
        return (
            "[emosi: khawatir]\n"
            "[ekspresi: soft]\n"
            "Balasan:\n"
            "Aku belum bisa terhubung ke LM Studio, ciko. Coba cek apakah local server LM Studio sudah aktif di http://127.0.0.1:1234/v1."
        )

    except requests.exceptions.Timeout:
        return (
            "[emosi: khawatir]\n"
            "[ekspresi: soft]\n"
            "Balasan:\n"
            "Modelnya kelamaan menjawab, ciko. Mungkin Qwen sedang berat. Coba kecilkan context atau pastikan model sudah selesai load."
        )

    except Exception as e:
        return (
            "[emosi: bingung]\n"
            "[ekspresi: confused]\n"
            "Balasan:\n"
            f"Aku kena error saat menghubungi LM Studio: {e}"
        )