from typing import Optional
from .sensor_base import Sensor

class DHT22(Sensor):
    """
    Representa o sensor DHT22 (Temperatura e Umidade).
    Contém a lógica pura de domínio para processamento de dados.
    """
    def __init__(self, sensor_id: str):
        super().__init__(sensor_id, "DHT22")
        # DHT22 não requer calibração complexa como o MQ4, mas mantemos a estrutura.
        self.is_calibrated = True 

    def process_raw_data(self, raw_value: dict) -> dict:
        """
        Processa o valor RAW (que é um dicionário com temp e hum) e retorna os resultados.
        """
        if not isinstance(raw_value, dict) or 'temperatura' not in raw_value or 'umidade' not in raw_value:
            raise ValueError("O valor RAW para DHT22 deve ser um dicionário com 'temperatura' e 'umidade'.")

        temperatura = raw_value['temperatura']
        umidade = raw_value['umidade']

        # Lógica de domínio simples: apenas validação de limites
        if not (-50 <= temperatura <= 80): # Limites típicos do DHT22
            raise ValueError(f"Temperatura fora da faixa esperada: {temperatura}°C")
        
        if not (0 <= umidade <= 100):
            raise ValueError(f"Umidade fora da faixa esperada: {umidade}%")

        return {
            "raw_value": raw_value,
            "temperatura": temperatura,
            "umidade": umidade
        }

    def __repr__(self):
        return f"DHT22(id='{self.id}')"
