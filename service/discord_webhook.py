import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK")

def send_error(title: str, description: str, color: int = 0xFF0000):
    payload = {
        "embeds": [
            {
                "title": f"🚨 {title}",
                "description": description,
                "color": color,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        ]
    }

    try:
        response = requests.post(WEBHOOK_URL, json=payload, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[WEBHOOK FAILED] {e}")

def send_warning(title: str, description: str):
    """Kirim embed warning (kuning)."""
    send_error(title, description, color=0xFFA500)

def send_success(title: str, description: str):
    """Kirim embed success (hijau)."""
    send_error(title, description, color=0x00FF00)