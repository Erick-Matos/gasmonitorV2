import threading
import uvicorn

from config import Config, setup_logging
from infrastructure import TCPListener
from infrastructure.api.api_backend import app, sensor_manager

# Configura o logger
logger = setup_logging()


def start_tcp_server():
    """Inicia o servidor TCP em uma thread separada."""

    def process_payload_callback(payload):
        # Adapta payload antigo {"sensor": "...", "valor": ...} para o novo formato
        if "sensor" in payload and "valor" in payload:
            payload["sensor_id"] = payload.pop("sensor")
            payload["raw_value"] = payload.pop("valor")
            payload.setdefault("sensor_type", "MQ4")

        sensor_manager.process_payload(payload)

    tcp_listener = TCPListener(Config.TCP_HOST, Config.TCP_PORT, process_payload_callback)

    try:
        tcp_listener.start()
    except KeyboardInterrupt:
        logger.info("Servidor TCP interrompido.")
    finally:
        tcp_listener.stop()


def start_api_server():
    """Inicia o servidor FastAPI."""
    logger.info(f"Iniciando API REST em http://{Config.TCP_HOST}:8000")
    uvicorn.run(app, host=Config.TCP_HOST, port=8000)


if __name__ == "__main__":
    logger.info("Iniciando GasMonitor com Arquitetura Limpa...")

    tcp_thread = threading.Thread(target=start_tcp_server, daemon=True)
    tcp_thread.start()

    # API roda na thread principal; thread TCP permanece ativa como daemon
    start_api_server()
