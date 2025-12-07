import os


class Config:
    # Servidor TCP
    TCP_HOST = os.getenv("TCP_HOST", "0.0.0.0")
    TCP_PORT = int(os.getenv("TCP_PORT", 8888))

    # Alertas Telegram
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "YOUR_CHAT_ID")

    # Sistema
    ALERT_LIMIT_PPM = float(os.getenv("ALERT_LIMIT_PPM", 3000.0))

    # Banco de Dados
    DB_PATH = os.getenv("DB_PATH", "gasmonitor.db")
