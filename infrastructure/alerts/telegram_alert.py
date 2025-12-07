import requests
from typing import Optional

from config import Config

# Valores em runtime (podem ser alterados via API)
_token = Config.TELEGRAM_BOT_TOKEN
_chat_id = Config.TELEGRAM_CHAT_ID


def set_tokens(token: str, chat_id: str):
    """Atualiza token e chat_id em runtime e em Config."""
    global _token, _chat_id
    _token = token or ""
    _chat_id = chat_id or ""
    Config.TELEGRAM_BOT_TOKEN = _token
    Config.TELEGRAM_CHAT_ID = _chat_id


def get_tokens() -> dict:
    return {"token": _token, "chat_id": _chat_id}


def send_alert(message: str) -> Optional[requests.Response]:
    """Envia uma mensagem de alerta via Telegram."""
    if not _token or not _chat_id or _token == "YOUR_BOT_TOKEN" or _chat_id == "YOUR_CHAT_ID":
        print("AVISO: Token ou Chat ID do Telegram nao configurados. Alerta nao enviado.")
        return None

    url = f"https://api.telegram.org/bot{_token}/sendMessage"
    payload = {"chat_id": _chat_id, "text": f"ALERTA GASMONITOR: {message}", "parse_mode": "Markdown"}

    try:
        response = requests.post(url, data=payload, timeout=10)
        response.raise_for_status()
        print("Alerta Telegram enviado.")
        return response
    except requests.exceptions.RequestException as e:
        print(f"ERRO ao enviar alerta Telegram: {e}")
        return None
