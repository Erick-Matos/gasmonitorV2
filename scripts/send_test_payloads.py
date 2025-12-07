import json
import socket
import time

TCP_HOST = "127.0.0.1"  # ajuste para o IP do backend
TCP_PORT = 8888         # mesma porta do backend (Config.TCP_PORT)

# Payload base de MQ4
base_payload = {
    "sensor_id": "MQ4-RPI",
    "sensor_type": "MQ4",
    "raw_value": 12000
}

def send_payload(payload: dict):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((TCP_HOST, TCP_PORT))
        data = (json.dumps(payload) + "\n").encode("utf-8")
        s.sendall(data)

if __name__ == "__main__":
    for i in range(10):
        p = base_payload.copy()
        # varia um pouco o raw_value para testar
        p["raw_value"] = base_payload["raw_value"] + i * 100
        # adiciona timestamp opcional
        p["timestamp_recepcao"] = int(time.time())
        print(f"Enviando payload {i+1}: {p}")
        send_payload(p)
        time.sleep(0.5)  # pequeno intervalo entre envios
    print("Concluido.")
