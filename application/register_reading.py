from domain.sensor_repository_interface import SensorRepositoryInterface
from domain import Sensor
from typing import Dict, Any

class RegisterReading:
    """
    Caso de Uso: Registrar Leitura.
    Responsável por persistir os dados processados pelo domínio.
    """
    def __init__(self, repository: SensorRepositoryInterface):
        self.repository = repository

    def execute(self, sensor: Sensor, processed_data: Dict[str, Any], timestamp: int):
        """
        Executa o registro da leitura.
        
        :param sensor: A instância do sensor (MQ4 ou DHT22).
        :param processed_data: O dicionário de dados processados pelo domínio.
        :param timestamp: O timestamp da leitura.
        """
        self.repository.save_reading(
            sensor_id=sensor.id,
            sensor_type=sensor.type,
            data=processed_data,
            timestamp=timestamp
        )
        sensor.update_timestamp(timestamp)
        # Poderia haver uma lógica para atualizar o status do sensor no repositório aqui,
        # mas por simplicidade, vamos manter o estado do sensor na memória do SensorManager.
