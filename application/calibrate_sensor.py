from domain.sensor_repository_interface import SensorRepositoryInterface
from domain import MQ4
from typing import Dict, Any, List
import time

class CalibrateSensor:
    """
    Caso de Uso: Calibrar Sensor.
    Gerencia o fluxo de calibração de um sensor MQ4.
    """
    def __init__(self, repository: SensorRepositoryInterface):
        self.repository = repository
        # Dicionário para armazenar as leituras RAW durante a calibração
        # {sensor_id: [(raw_value, voltage), ...]}
        self.calibration_data: Dict[str, List[tuple]] = {}
        # Dicionário para armazenar o estado de calibração na memória
        # {sensor_id: {"inicio": timestamp, "mq4_instance": MQ4}}
        self.in_calibration: Dict[str, Dict[str, Any]] = {}

    def start_calibration(self, sensor_id: str, mq4_instance: MQ4):
        """ Inicia o processo de coleta de dados para calibração. """
        if sensor_id in self.in_calibration:
            raise ValueError(f"Calibração para {sensor_id} já está em andamento.")
        
        start_time = int(time.time())
        self.calibration_data[sensor_id] = []
        self.in_calibration[sensor_id] = {"inicio": start_time, "mq4_instance": mq4_instance}
        
        self.repository.set_calibration_status(sensor_id, "INICIADA", start_time, 0)

    def collect_calibration_sample(self, sensor_id: str, raw_value: int):
        """ Coleta uma amostra de dados RAW para calibração. """
        if sensor_id not in self.in_calibration:
            raise ValueError(f"Calibração para {sensor_id} não foi iniciada.")
        
        mq4_instance = self.in_calibration[sensor_id]["mq4_instance"]
        
        # Processa o RAW para obter a voltagem e o RS (lógica de domínio)
        voltage = mq4_instance._ads1115_raw_to_volts(raw_value)
        rs = mq4_instance._calculate_rs(voltage)
        
        if rs is not None:
            self.calibration_data[sensor_id].append(rs)
            
        samples = len(self.calibration_data[sensor_id])
        self.repository.set_calibration_status(sensor_id, "COLETANDO", self.in_calibration[sensor_id]["inicio"], samples)

    def finalize_calibration(self, sensor_id: str) -> float:
        """ Finaliza a calibração, calcula o novo R0 e persiste. """
        if sensor_id not in self.in_calibration:
            raise ValueError(f"Calibração para {sensor_id} não foi iniciada.")
        
        mq4_instance = self.in_calibration[sensor_id]["mq4_instance"]
        rs_list = self.calibration_data.pop(sensor_id)
        self.in_calibration.pop(sensor_id)
        
        if not rs_list:
            self.repository.set_calibration_status(sensor_id, "FINALIZADA")
            raise ValueError("Nenhuma amostra válida coletada para calibração.")

        # O cálculo do novo R0 é feito pelo objeto de domínio MQ4
        new_ro = mq4_instance.calibrate(rs_list)
        
        # Persiste o novo R0 e o status
        self.repository.save_calibration(sensor_id, new_ro, int(time.time()), "GLP")
        self.repository.set_calibration_status(sensor_id, "FINALIZADA")
        
        return new_ro
