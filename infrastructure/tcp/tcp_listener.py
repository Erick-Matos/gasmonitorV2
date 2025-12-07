import socket
import threading
import json
import time
from typing import Callable


class TCPListener:
    """Servidor TCP simples que encaminha payloads para a camada de aplicacao."""

    def __init__(self, host: str, port: int, callback_process_payload: Callable[[dict], None]):
        self.host = host
        self.port = port
        self.callback_process_payload = callback_process_payload
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.is_running = False

    def _handle_client(self, conn: socket.socket, addr: tuple):
        print(f"Conexao estabelecida com {addr}")
        buffer = ""
        try:
            while self.is_running:
                data = conn.recv(4096)
                if not data:
                    break

                buffer += data.decode("utf-8", errors="ignore")
                *messages, buffer = buffer.split("\n")
                for raw in messages:
                    raw = raw.strip()
                    if not raw:
                        continue
                    try:
                        payload = json.loads(raw)
                        payload.setdefault("timestamp_recepcao", int(time.time()))
                        self.callback_process_payload(payload)
                    except json.JSONDecodeError:
                        print(f"Erro de JSON no payload de {addr}: {raw!r}")
                    except Exception as e:
                        print(f"Erro ao processar payload de {addr}: {e}")
        finally:
            print(f"Conexao encerrada com {addr}")
            conn.close()

    def start(self):
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.is_running = True
            print(f"Servidor TCP escutando em {self.host}:{self.port}")

            while self.is_running:
                try:
                    conn, addr = self.server_socket.accept()
                    client_thread = threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True)
                    client_thread.start()
                except socket.timeout:
                    continue
                except OSError:
                    break
        except Exception as e:
            print(f"Erro ao iniciar o servidor TCP: {e}")
        finally:
            self.stop()

    def stop(self):
        self.is_running = False
        try:
            self.server_socket.close()
            print("Servidor TCP parado.")
        except Exception as e:
            print(f"Erro ao fechar o socket: {e}")
