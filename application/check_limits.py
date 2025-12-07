from domain import MQ4
from infrastructure.alerts.telegram_alert import send_alert
from typing import Dict, Any

class CheckLimits:
    """
    Caso de Uso: Checar Limites.
    Responsável por verificar se o PPM de um sensor MQ4 excede o limite de alerta.
    """
    def __init__(self, limit_ppm: float):
        self.limit_ppm = limit_ppm

    def set_limit(self, new_limit: float):
        """Atualiza o limite de PPM usado para alertas."""
        self.limit_ppm = new_limit

    def execute(self, sensor_id: str, processed_data: Dict[str, Any]):
        """
        Verifica o limite e dispara o alerta.
        
        :param sensor_id: O ID do sensor.
        :param processed_data: O dicionário de dados processados.
        """
        ppm = processed_data.get("ppm")
        
        if ppm is not None and ppm > self.limit_ppm:
            message = f"ALERTA! Sensor {sensor_id} atingiu {ppm:.2f} ppm (Limite: {self.limit_ppm} ppm)."
            send_alert(message)
            # O alerta é uma função da Infraestrutura, mas a decisão de alertar é da Aplicação.
