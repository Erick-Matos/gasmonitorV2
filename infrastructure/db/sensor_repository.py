import json
import sqlite3
from typing import Optional, Dict, Any, List

from config import Config
from domain.sensor_repository_interface import SensorRepositoryInterface


class SQLiteSensorRepository(SensorRepositoryInterface):
    """Repositorio de sensores usando SQLite."""

    def __init__(self):
        self.db_path = Config.DB_PATH
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT NOT NULL,
                sensor_type TEXT NOT NULL,
                timestamp INTEGER NOT NULL,
                data TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS calibrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sensor_id TEXT NOT NULL,
                ro_value REAL NOT NULL,
                timestamp INTEGER NOT NULL,
                gas_alvo TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS calibration_status (
                sensor_id TEXT PRIMARY KEY,
                estado TEXT NOT NULL,
                inicio INTEGER,
                amostras INTEGER
            )
            """
        )

        conn.commit()
        conn.close()

    def get_sensor_ro(self, sensor_id: str) -> Optional[float]:
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT ro_value FROM calibrations
            WHERE sensor_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
            """,
            (sensor_id,),
        )

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else None

    def save_reading(self, sensor_id: str, sensor_type: str, data: Dict[str, Any], timestamp: int):
        conn = self._get_connection()
        cursor = conn.cursor()

        data_json = json.dumps(data)

        cursor.execute(
            """
            INSERT INTO readings (sensor_id, sensor_type, timestamp, data)
            VALUES (?, ?, ?, ?)
            """,
            (sensor_id, sensor_type, timestamp, data_json),
        )

        conn.commit()
        conn.close()

    def save_calibration(self, sensor_id: str, ro_value: float, timestamp: int, gas_alvo: str):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO calibrations (sensor_id, ro_value, timestamp, gas_alvo)
            VALUES (?, ?, ?, ?)
            """,
            (sensor_id, ro_value, timestamp, gas_alvo),
        )

        conn.commit()
        conn.close()

    def get_last_readings(self, sensor_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT timestamp, data FROM readings
            WHERE sensor_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (sensor_id, limit),
        )

        results = cursor.fetchall()
        conn.close()

        leituras = []
        for ts, data_json in results:
            try:
                parsed = json.loads(data_json)
            except json.JSONDecodeError:
                parsed = {"raw_data": data_json}
            parsed["timestamp"] = ts
            leituras.append(parsed)
        return leituras

    def get_readings_by_range(self, sensor_id: str, start_ts: int, end_ts: int) -> List[Dict[str, Any]]:
        """Retorna leituras no intervalo [start_ts, end_ts]."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT timestamp, data FROM readings
            WHERE sensor_id = ? AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
            """,
            (sensor_id, start_ts, end_ts),
        )

        results = cursor.fetchall()
        conn.close()

        leituras = []
        for ts, data_json in results:
            try:
                parsed = json.loads(data_json)
            except json.JSONDecodeError:
                parsed = {"raw_data": data_json}
            parsed["timestamp"] = ts
            leituras.append(parsed)
        return leituras

    def get_all_sensors_status(self) -> Dict[str, Any]:
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT c.sensor_id, c.ro_value, c.timestamp, c.gas_alvo
            FROM calibrations c
            INNER JOIN (
                SELECT sensor_id, MAX(timestamp) as max_ts
                FROM calibrations
                GROUP BY sensor_id
            ) AS latest ON c.sensor_id = latest.sensor_id AND c.timestamp = latest.max_ts
            """
        )

        results = cursor.fetchall()
        conn.close()

        status = {}
        for sensor_id, ro_value, timestamp, gas_alvo in results:
            status[sensor_id] = {
                "ro": ro_value,
                "timestamp": timestamp,
                "gas_alvo": gas_alvo,
                "calibracao_status": self.get_calibration_status(sensor_id),
            }
        return status

    def set_calibration_status(
        self, sensor_id: str, estado: str, inicio: Optional[int] = None, amostras: Optional[int] = None
    ):
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT OR REPLACE INTO calibration_status (sensor_id, estado, inicio, amostras)
            VALUES (?, ?, ?, ?)
            """,
            (sensor_id, estado, inicio, amostras),
        )

        conn.commit()
        conn.close()

    def get_calibration_status(self, sensor_id: str) -> Dict[str, Any]:
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT estado, inicio, amostras FROM calibration_status
            WHERE sensor_id = ?
            """,
            (sensor_id,),
        )

        result = cursor.fetchone()
        conn.close()

        if result:
            return {
                "estado": result[0],
                "inicio": result[1],
                "amostras": result[2],
            }

        return {"estado": "NAO_INICIADA", "inicio": None, "amostras": 0}
