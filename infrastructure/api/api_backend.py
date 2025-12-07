from typing import Dict, Any, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from application import SensorManager
from infrastructure import SQLiteSensorRepository
from infrastructure.alerts.telegram_alert import get_tokens, set_tokens
from config import Config

repository = SQLiteSensorRepository()
sensor_manager = SensorManager(repository, Config.ALERT_LIMIT_PPM)

app = FastAPI(
    title="GasMonitor API",
    description="API REST para monitoramento e calibracao de sensores de gas (MQ4) e DHT22.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # liberar tudo no dev
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/status", response_model=Dict[str, Any], summary="Status geral do sistema")
async def get_system_status():
    """Retorna o status de todos os sensores monitorados."""
    return sensor_manager.get_all_sensors_summary()


@app.get("/sensor/{sensor_id}/status", response_model=Dict[str, Any], summary="Status de um sensor especifico")
async def get_sensor_status(sensor_id: str):
    """Retorna o status detalhado de um sensor, incluindo R0 e estado de calibracao."""
    status = sensor_manager.get_sensor_status(sensor_id)
    if "error" in status:
        raise HTTPException(status_code=404, detail=status["error"])
    return status


@app.post("/sensor/{sensor_id}/calibrate/start", summary="Inicia a calibracao de um sensor MQ4")
async def start_calibration(sensor_id: str):
    """Inicia o processo de coleta de amostras para calibracao do R0 de um sensor MQ4."""
    try:
        sensor_manager.start_calibration(sensor_id)
        return {"message": f"Calibracao para {sensor_id} iniciada. Envie leituras em ar limpo."}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/sensor/{sensor_id}/calibrate/finalize", summary="Finaliza a calibracao de um sensor MQ4")
async def finalize_calibration(sensor_id: str):
    """Finaliza a calibracao, calcula o novo R0 e o persiste no banco de dados."""
    try:
        new_ro = sensor_manager.finalize_calibration(sensor_id)
        return {"message": f"Calibracao para {sensor_id} finalizada. Novo R0: {new_ro:.2f}"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/sensor/{sensor_id}/readings", response_model=List[Dict[str, Any]], summary="Ultimas leituras de um sensor")
async def get_last_readings(sensor_id: str, limit: int = 10):
    """Retorna as ultimas leituras registradas para um sensor."""
    return repository.get_last_readings(sensor_id, limit)


@app.get(
    "/sensor/{sensor_id}/readings/range",
    response_model=List[Dict[str, Any]],
    summary="Leituras em intervalo de tempo",
)
async def get_readings_range(sensor_id: str, start: Optional[int] = None, end: Optional[int] = None):
    """Retorna leituras entre timestamps UNIX (segundos)."""
    if start is None or end is None:
        raise HTTPException(status_code=400, detail="Parametros 'start' e 'end' sao obrigatorios (timestamp em segundos).")
    if start > end:
        raise HTTPException(status_code=400, detail="'start' deve ser menor ou igual a 'end'.")
    return repository.get_readings_by_range(sensor_id, start, end)


@app.get("/alert/limit", summary="Obtem limite de alerta em PPM")
async def get_alert_limit():
    return {"limite_ppm": sensor_manager.limit_ppm}


@app.post("/alert/limit", summary="Define limite de alerta em PPM")
async def set_alert_limit(payload: Dict[str, Any]):
    limite = payload.get("limite_ppm")
    try:
        limite = float(limite)
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="limite_ppm deve ser numerico.")
    if limite <= 0:
        raise HTTPException(status_code=400, detail="limite_ppm deve ser maior que zero.")

    sensor_manager.limit_ppm = limite
    # Atualiza também o caso de uso já instanciado
    sensor_manager.check_limits_uc.set_limit(limite)
    Config.ALERT_LIMIT_PPM = limite
    return {"message": "Limite atualizado", "limite_ppm": limite}


@app.get("/telegram/status", summary="Status do Telegram")
async def telegram_status():
    return get_tokens()


@app.post("/telegram/config", summary="Configura token/chat do Telegram")
async def telegram_config(payload: Dict[str, Any]):
    token = payload.get("token", "") or ""
    chat_id = payload.get("chat_id", "") or ""
    set_tokens(token, chat_id)
    return {"message": "Config Telegram atualizada", "token": token, "chat_id": chat_id}
