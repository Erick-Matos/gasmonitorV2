import json
import socket
import time
from typing import Iterable

TCP_HOST = "127.0.0.1"  # ajuste para o IP do backend
TCP_PORT = 8888         # mesma porta do backend (Config.TCP_PORT)
SENSOR_ID = "MQ4-RPI"


def send_payload(raw_value: int):
    payload = {
        "sensor_id": SENSOR_ID,
        "sensor_type": "MQ4",
        "raw_value": raw_value,
        "timestamp_recepcao": int(time.time()),
    }
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((TCP_HOST, TCP_PORT))
        s.sendall((json.dumps(payload) + "\n").encode("utf-8"))


def ramp_values(start: int, stop: int, step: int) -> Iterable[int]:
    v = start
    while v <= stop:
        yield v
        v += step


if __name__ == "__main__":
    start_raw = 2000
    end_raw = 20000
    step = 1000
    delay = 5  # segundos entre envios (~2 minutos total)

    total = 0
    for raw in ramp_values(start_raw, end_raw, step):
        print(f"Enviando RAW={raw}")
        send_payload(raw)
        total += 1
        time.sleep(delay)

    print(f"Concluido. {total} leituras enviadas de {start_raw} até {end_raw}.")
