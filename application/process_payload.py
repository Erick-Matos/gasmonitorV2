import time
from typing import Dict, Any

from domain import SensorFactory, Sensor, MQ4
from domain.sensor_repository_interface import SensorRepositoryInterface
from .register_reading import RegisterReading
from .check_limits import CheckLimits
from .calibrate_sensor import CalibrateSensor


class SensorManager:
    """Gerenciador de sensores: mantem estado e orquestra casos de uso."""

    def __init__(self, repository: SensorRepositoryInterface, limit_ppm: float):
        self.repository = repository
        self.sensors: Dict[str, Sensor] = {}
        self.limit_ppm = limit_ppm

        self.register_reading_uc = RegisterReading(repository)
        self.check_limits_uc = CheckLimits(limit_ppm)
        self.calibrate_sensor_uc = CalibrateSensor(repository)

        self._load_initial_state()

    def _load_initial_state(self):
        """Carrega o estado inicial dos sensores (principalmente o R0)."""
        all_status = self.repository.get_all_sensors_status()

        for sensor_id, status in all_status.items():
            # Assume MQ4 se ha R0 persistido; demais sensores exigem info extra no payload
            if "ro" in status and status["ro"] is not None:
                try:
                    sensor = SensorFactory.create_sensor("MQ4", sensor_id, status["ro"])
                    self.sensors[sensor_id] = sensor

                    # Se a calibracao estava em andamento, reinicia o estado em memoria
                    cal_status = self.repository.get_calibration_status(sensor_id)
                    if cal_status["estado"] in {"INICIADA", "COLETANDO"}:
                        print(
                            f"ATENCAO: Calibracao de {sensor_id} estava em andamento e foi perdida. "
                            "Reinicie a calibracao."
                        )
                        self.repository.set_calibration_status(sensor_id, "FINALIZADA")

                except ValueError:
                    # Ignora tipos desconhecidos
                    pass

    def get_sensor(self, sensor_id: str, sensor_type: str) -> Sensor:
        """Obtem ou cria uma instancia de sensor."""
        if sensor_id not in self.sensors:
            initial_ro = self.repository.get_sensor_ro(sensor_id) if sensor_type == "MQ4" else None
            sensor = SensorFactory.create_sensor(sensor_type, sensor_id, initial_ro)
            self.sensors[sensor_id] = sensor
            return sensor

        return self.sensors[sensor_id]

    def process_payload(self, payload: Dict[str, Any]):
        """Processa payloads recebidos pela camada de infra."""
        sensor_id = payload.get("sensor_id")
        sensor_type = payload.get("sensor_type")
        raw_value = payload.get("raw_value")
        # Aceita timestamp enviado pelo dispositivo (timestamp_envio) ou gera na chegada
        timestamp = payload.get("timestamp_recepcao") or payload.get("timestamp_envio") or int(time.time())

        if not all([sensor_id, sensor_type, raw_value is not None]):
            print(f"Payload invalido: {payload}")
            return

        try:
            sensor = self.get_sensor(sensor_id, sensor_type)

            # Prioriza fluxo de calibracao
            cal_status = self.repository.get_calibration_status(sensor_id)
            if cal_status["estado"] in {"INICIADA", "COLETANDO"}:
                if isinstance(sensor, MQ4):
                    self.calibrate_sensor_uc.collect_calibration_sample(sensor_id, raw_value)
                return

            processed_data = sensor.process_raw_data(raw_value)

            self.register_reading_uc.execute(sensor, processed_data, timestamp)

            if isinstance(sensor, MQ4):
                self.check_limits_uc.execute(sensor_id, processed_data)

        except ValueError as e:
            print(f"Erro de processamento de dominio/validacao: {e}")
        except Exception as e:
            print(f"Erro inesperado no processamento do payload: {e}")

    def start_calibration(self, sensor_id: str):
        """Inicia a calibracao via API/Interface."""
        sensor = self.sensors.get(sensor_id)
        if not sensor or not isinstance(sensor, MQ4):
            raise ValueError(f"Sensor {sensor_id} nao encontrado ou nao e um MQ4.")

        self.calibrate_sensor_uc.start_calibration(sensor_id, sensor)

    def finalize_calibration(self, sensor_id: str) -> float:
        """Finaliza a calibracao via API/Interface."""
        sensor = self.sensors.get(sensor_id)
        if not sensor or not isinstance(sensor, MQ4):
            raise ValueError(f"Sensor {sensor_id} nao encontrado ou nao e um MQ4.")

        new_ro = self.calibrate_sensor_uc.finalize_calibration(sensor_id)
        sensor.ro = new_ro
        sensor.is_calibrated = True
        return new_ro

    def get_sensor_status(self, sensor_id: str) -> Dict[str, Any]:
        """Retorna o status atual de um sensor."""
        sensor = self.sensors.get(sensor_id)
        if not sensor:
            return {"error": "Sensor nao encontrado"}

        status = sensor.to_dict()
        status["ro_atual"] = sensor.ro if isinstance(sensor, MQ4) else None
        status["calibracao_status"] = self.repository.get_calibration_status(sensor_id)
        status["limite_ppm"] = self.limit_ppm
        return status

    def get_all_sensors_summary(self) -> Dict[str, Any]:
        """Retorna um resumo de todos os sensores."""
        summary = {}
        for sensor_id in self.sensors:
            summary[sensor_id] = self.get_sensor_status(sensor_id)
        return summary
