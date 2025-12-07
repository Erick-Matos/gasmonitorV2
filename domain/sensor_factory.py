from .mq4 import MQ4
from .dht22 import DHT22
from .sensor_base import Sensor
from typing import Optional

class SensorFactory:
    """
    Fábrica de Sensores.
    Responsável por instanciar o tipo correto de sensor com base no tipo fornecido.
    """
    @staticmethod
    def create_sensor(sensor_type: str, sensor_id: str, initial_ro: Optional[float] = None) -> Sensor:
        """
        Cria uma instância do sensor.
        
        :param sensor_type: O tipo de sensor (ex: 'MQ4', 'DHT22').
        :param sensor_id: O ID único do sensor.
        :param initial_ro: O valor inicial de R0 (apenas para sensores MQ).
        :return: Uma instância da classe Sensor correspondente.
        :raises ValueError: Se o tipo de sensor for desconhecido.
        """
        if sensor_type == "MQ4":
            # O R0 inicial deve vir do banco de dados (Infraestrutura)
            # Mas o Factory, que é Domínio, não deve saber disso.
            # Ele recebe o R0 como parâmetro opcional.
            if initial_ro is not None:
                return MQ4(sensor_id, initial_ro)
            return MQ4(sensor_id)
        
        elif sensor_type == "DHT22":
            return DHT22(sensor_id)
        
        else:
            raise ValueError(f"Tipo de sensor desconhecido: {sensor_type}")
