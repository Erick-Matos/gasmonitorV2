from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List

class SensorRepositoryInterface(ABC):
    """
    Interface abstrata (Porta) para o Repositório de Sensores.
    A camada de Aplicação dependerá desta interface, não da implementação concreta.
    """

    @abstractmethod
    def get_sensor_ro(self, sensor_id: str) -> Optional[float]:
        """ Obtém o valor de R0 atual para um sensor MQ. """
        pass

    @abstractmethod
    def save_reading(self, sensor_id: str, sensor_type: str, data: Dict[str, Any], timestamp: int):
        """ Salva uma nova leitura do sensor. """
        pass

    @abstractmethod
    def save_calibration(self, sensor_id: str, ro_value: float, timestamp: int, gas_alvo: str):
        """ Registra uma nova calibração de R0. """
        pass

    @abstractmethod
    def get_last_readings(self, sensor_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """ Obtém as últimas leituras de um sensor. """
        pass

    @abstractmethod
    def get_readings_by_range(self, sensor_id: str, start_ts: int, end_ts: int) -> List[Dict[str, Any]]:
        """ Obtém leituras dentro de um intervalo de tempo (timestamp em segundos). """
        pass

    @abstractmethod
    def get_all_sensors_status(self) -> Dict[str, Any]:
        """ Obtém o status de calibração e R0 de todos os sensores. """
        pass

    @abstractmethod
    def set_calibration_status(self, sensor_id: str, status: str, start_time: Optional[int] = None, samples: Optional[int] = None):
        """ Atualiza o status de calibração de um sensor. """
        pass

    @abstractmethod
    def get_calibration_status(self, sensor_id: str) -> Dict[str, Any]:
        """ Obtém o status atual de calibração de um sensor. """
        pass
