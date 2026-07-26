import json
import requests
import os
import csv
from discord_webhook import send_error, send_success, send_warning
from datetime import datetime, timezone, timedelta
from bs4 import BeautifulSoup
from dotenv import load_dotenv

def scrape_data(input_lokasi=None):

    load_dotenv()
    web_url = os.getenv("WEB_URL")

    # 1.  CEK HTML
    if not web_url:
        msg = "Web Tidak Ditemukan"
        send_error("Config Error", msg)
        raise ValueError(msg)

    # 2. Request Ke Web
    try:
        response = requests.get(web_url, timeout=30)
        response.raise_for_status()
    except requests.RequestException as e:
        msg = f"Gagal fetch data dari {web_url}"
        send_error("Request Failed", msg)
        raise

    html = response.text

    # 3. Parse HTML
    soup = BeautifulSoup(html, "html.parser")
    script = soup.find("script", id="__NUXT_DATA__")

    if script is None:
        msg = ("Struktur HTML berubah! Tag `<script id='__NUXT_DATA__'>` tidak ditemukan.")
        send_error("HTML Structure Changed", msg)
        raise RuntimeError("Script __NUXT_DATA__ tidak ditemukan di HTML")

    # 4. Parse JSON
    try:
        nuxt = json.loads(script.string)
    except (json.JSONDecodeError, TypeError) as e:
        msg = (
            f"Gagal parse JSON dari `__NUXT_DATA__`.\n"
            f"Error: `{e}`\n"
            f"Preview konten script (200 karakter):\n```\n{str(script.string)[:200]}\n```"
        )
        send_error("JSON Parse Error", msg)
        raise

    # 5. Fungsi Jam
    tz_gmt7 = timezone(timedelta(hours=7))
    now_gmt7 = datetime.now(tz_gmt7)
    current_hour = now_gmt7.hour - 1 # Di Kurang 1 Karena Update Data pasti untuk 1 jam Sebelumnya
    current_time_str = now_gmt7.strftime("%Y-%m-%d %H:%M:%S %Z")

    # 6. Data Collect
    data_pm25 = []
    for item in nuxt:
        if not isinstance(item, dict):
            continue

        if "LOKASI" not in item:
            continue

        if input_lokasi is not None and nuxt[item["LOKASI"]] not in input_lokasi:
            continue

        # Validasi Jam
        try:
            raw_jam = nuxt[item["JAM"]]
            data_hour = int(str(raw_jam).split(":")[0])
        except (ValueError, TypeError, KeyError):
            continue

        if data_hour != current_hour:
            msg = (
                f"Data **tidak valid** — jam tidak cocok dengan waktu server.\n\n"
                f"• **Jam data:** `{data_hour}`\n"
                f"• **Jam server (GMT+7):** `{current_hour}` ({current_time_str})\n\n"
            )
            send_error("Data Not Updated", msg)
            raise ValueError(
                f"Jam Data ({data_hour}), tidak sama dengan jam server ({current_hour})"
            )

        # 7. Append Data Valid
        try:
            data_pm25.append({
                "filename": nuxt[item["nama_file"]],
                "location": nuxt[item["LOKASI"]],
                "hour": nuxt[item["JAM"]],
                "pm25": nuxt[item["PM25"]],
                "condition": nuxt[item["KONDISI"]],
                "lat": float(nuxt[item["LAT"]]),
                "lon": float(nuxt[item["LON"]]),
            })
        except (KeyError, ValueError) as e:
            lokasi = nuxt.get(item.get("LOKASI"), "unknown")
            msg = (
                f"Gagal memproses data lokasi `{lokasi}`.\n"
                f"Error: `{e}`"
            )
            send_warning("Data Processing Error", msg)
            continue

    # ── 7. CEK HASIL AKHIR ──
    if len(data_pm25) == 0:
        msg = (
            f"Tidak ada data valid yang ditemukan.\n"
            f"• Jam server (GMT+7): `{current_hour}`\n"
            f"• Lokasi filter: `{input_lokasi or 'semua'}`\n\n"
            f"Mungkin data belum update atau website sedang maintenance."
        )
        send_warning("No Valid Data", msg)

    return data_pm25

debug_hasil = scrape_data(input_lokasi=("Kemayoran", "Sleman", "Medan"))
print(debug_hasil)