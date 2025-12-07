from abc import ABC, abstractmethod
from typing import Optional

class Sensor(ABC):
    """
    Classe base abstrata para todos os sensores.
    Define a interface que o domínio e a aplicação usarão.
    """
    def __init__(self, sensor_id: str, sensor_type: str):
        self.id = sensor_id
        self.type = sensor_type
        self.last_reading_timestamp: Optional[int] = None
        self.is_calibrated: bool = False

    @abstractmethod
    def process_raw_data(self, raw_value: float) -> dict:
        """
        Processa o valor RAW do sensor e retorna um dicionário de resultados.
        """
        pass

    def update_timestamp(self, timestamp: int):
        self.last_reading_timestamp = timestamp

    def set_calibrated_status(self, status: bool):
        self.is_calibrated = status

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "last_reading_timestamp": self.last_reading_timestamp,
            "is_calibrated": self.is_calibrated
        }
