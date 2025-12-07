# GasMonitor – Visão Técnica do Servidor (Clean Architecture)

Este README foca apenas no servidor backend (camadas domínio/aplicação/infra). O dispositivo de borda (Raspberry Pi + ADS1115 + MQ-4) não está neste repositório; ele envia JSON bruto via socket TCP.

## 1. Arquitetura do Servidor
### 1.1 Estrutura de Pastas (backend)
```
backend/
├─ application/          # Casos de uso
│  ├─ process_payload.py (SensorManager)
│  ├─ register_reading.py
│  ├─ check_limits.py
│  └─ calibrate_sensor.py
├─ config/               # Configuração e logging
│  ├─ config.py
│  └─ logger_config.py
├─ domain/               # Entidades e lógica de domínio
│  ├─ sensor_base.py
│  ├─ mq4.py
│  ├─ dht22.py
│  ├─ sensor_factory.py
│  └─ sensor_repository_interface.py
├─ infrastructure/       # Adaptadores (TCP, API, DB, alertas)
│  ├─ tcp/
│  │  └─ tcp_listener.py
│  ├─ api/
│  │  └─ api_backend.py
│  ├─ db/
│  │  └─ sensor_repository.py
│  └─ alerts/
│     └─ telegram_alert.py
├─ scripts/              # Utilitários de teste (envio de payloads)
│  ├─ send_test_payloads.py
│  └─ send_burst_payloads.py
├─ frontend/             # (fora do escopo do servidor)
├─ run_backend.py        # Bootstrap TCP + API
├─ run_all.ps1           # Sobe backend + servidor estático do frontend
├─ gasmonitor.db         # Banco SQLite gerado em runtime
└─ gasmonitor/           # Pacote wrapper que re-exporta módulos (espelham domínio/aplicação/infra)
```

### 1.2 Camadas da Clean Architecture
- **Domínio**
  - `domain/sensor_base.py` – classe abstrata `Sensor` (id, type, timestamp, is_calibrated; `process_raw_data` abstrato).
  - `domain/mq4.py` – entidade `MQ4` com lógica de conversão RAW→V, cálculo de RS, R0 e PPM (GLP). Calibração usa fator de ar limpo 4.4 (datasheet MQ-4) para obter R0.
  - `domain/dht22.py` – entidade `DHT22`, valida temperatura/umidade.
  - `domain/sensor_factory.py` – fábrica para instanciar sensores (`MQ4`, `DHT22`), injeta `ro` opcional.
  - `domain/sensor_repository_interface.py` – interface do repositório (persistência e status de calibração).
- **Aplicação**
  - `application/process_payload.py` – `SensorManager`: orquestra payloads do TCP, mantém sensores em memória, despacha para casos de uso, controla calibração.
  - `application/register_reading.py` – `RegisterReading`: persiste leituras via repositório.
  - `application/check_limits.py` – `CheckLimits`: compara PPM com limite e dispara alerta Telegram.
  - `application/calibrate_sensor.py` – `CalibrateSensor`: fluxo de calibração (coleta RS, calcula novo R0, persiste).
- **Infraestrutura**
  - `infrastructure/tcp/tcp_listener.py` – servidor TCP (threading) que aceita conexões, parseia JSON newline-delimitado e chama `SensorManager.process_payload`.
  - `infrastructure/api/api_backend.py` – API FastAPI (routers REST para status, leituras, calibração, alertas Telegram).
  - `infrastructure/db/sensor_repository.py` – `SQLiteSensorRepository` (SQLite puro) implementa `SensorRepositoryInterface`.
  - `infrastructure/alerts/telegram_alert.py` – envio de alertas via Telegram (`requests`), tokens mutáveis em runtime.
  - `config/logger_config.py` – setup de logging básico (stdout).
  - `run_backend.py` – inicia TCP em thread daemon e API FastAPI (uvicorn) na main thread; adapta payload legado `{sensor, valor}`.

### 1.3 Tecnologias do Servidor
- Linguagem: Python (pyc indica CPython 3.13; versão explícita não fixada).
- Framework web: FastAPI (em `infrastructure/api/api_backend.py`).
- Servidor ASGI: uvicorn (chamado em `run_backend.py`).
- Banco: SQLite via `sqlite3` da stdlib.
- Principais libs: `fastapi`, `uvicorn`, `requests` (alerta Telegram), `json`, `socket`, `threading`, `time`.
- Não há `requirements.txt`; dependências inferidas pelos imports acima.

## 2. Constantes e Configurações
### 2.1 Constantes de Hardware (lado servidor)
- `domain/mq4.py`: `VCC = 5.0` (V de alimentação do sensor); `RL_OHMS = 10000.0` (10 kΩ carga).
- Conversão ADC: `_ads1115_raw_to_volts` assume ADS1115 ganho 2/3 (±6.144 V) → 0,1875 mV/bit: `voltage = raw * 0.0001875`.

### 2.2 Constantes do Modelo MQ-4 (GLP)
- `domain/mq4.py` `GLP_CURVA = {"A": 99.2, "B": -1.52, "GAS_ALVO": "GLP"}`.
- `CLEAN_AIR_RATIO = 4.4` (RS/R0 em ar limpo, datasheet MQ-4).
- Comentário indica coeficientes ajustados da curva de sensibilidade GLP no datasheet MQ-4.

### 2.3 Configurações do Servidor (`config/config.py`)
- TCP host/porta: `TCP_HOST` default `0.0.0.0`, `TCP_PORT` default `8888`.
- Limite de alerta PPM: `ALERT_LIMIT_PPM` default `3000.0`.
- DB SQLite: `DB_PATH` default `gasmonitor.db` (no diretório raiz).
- Telegram: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (placeholders por padrão).
- API REST: exposta em `run_backend.py` na porta `8000` usando `Config.TCP_HOST` como host.

## 3. Lógica de Negócio (Domínio)
### 3.1 Cálculo de RS
- Arquivo: `domain/mq4.py`
- RAW (16 bits) → Vout: `voltage = raw * 0.0001875`.
- RS: `_calculate_rs` retorna `RL * (VCC - Vout) / Vout`, com guarda para `voltage <= 0` ou `>= VCC` (retorna `None`).

### 3.2 Cálculo de PPM
- Arquivo: `domain/mq4.py`
- Fórmula: `ppm = A * (Rs / R0) ** B`.
- Usa `self.ro` (R0 em ar limpo). Se `rs` é `None` ou `ro == 0`, retorna `0.0`.
- Trata `OverflowError` (retorna `99999.99`) e `ValueError` (retorna `0.0`).
- Resultado é truncado para `>= 0` com `max(0.0, ppm)`.

### 3.3 Classe do Sensor MQ-4
- Arquivo: `domain/mq4.py`, classe `MQ4(Sensor)`.
- Atributos: `id`, `type="MQ4"`, `ro` (R0), `is_calibrated`, `last_reading_timestamp`.
- Métodos principais: `_ads1115_raw_to_volts`, `_calculate_rs`, `_calculate_ppm`, `process_raw_data(raw)`, `calibrate(rs_list)`, `get_ro()`.
- `process_raw_data` devolve dict: `{raw_value, voltage, rs, ro, ppm, gas_alvo}`.
- `calibrate` define novo `ro` como média de RS dividida pelo fator de ar limpo 4.4 (datasheet), marca calibrado.

## 4. Casos de Uso (Aplicação)
### 4.1 SensorManager (`application/process_payload.py`)
- Mantém sensores em memória e carrega `ro` inicial do repositório (`get_all_sensors_status`).
- `process_payload(payload)`: valida campos, pega/instancia sensor (via `SensorFactory`), checa status de calibração:
  - Se estado em `{INICIADA, COLETANDO}` e sensor é `MQ4`, delega para `CalibrateSensor.collect_calibration_sample` e retorna.
  - Caso normal: `sensor.process_raw_data(raw_value)` → `RegisterReading.execute` → `CheckLimits.execute` (para MQ4).
- Converte payload legado `{sensor, valor}` em `run_backend.py` antes de chegar aqui.
- Expõe métodos para iniciar/finalizar calibração e consultar status/summary.

### 4.2 RegisterReading (`application/register_reading.py`)
- Persiste via `repository.save_reading(sensor_id, sensor_type, data, timestamp)` e atualiza timestamp do sensor em memória.

### 4.3 CalibrateSensor (`application/calibrate_sensor.py`)
- `start_calibration`: zera buffers, marca status `INICIADA` no repositório com timestamp e 0 amostras.
- `collect_calibration_sample`: converte RAW→V→RS com métodos do `MQ4`; se RS válido, adiciona e marca status `COLETANDO` com contagem.
- `finalize_calibration`: se há amostras, calcula `new_ro = mq4.calibrate(rs_list)` (média de RS / 4.4), salva em `calibrations`, marca `FINALIZADA` e retorna `new_ro`; se sem amostras, marca `FINALIZADA` e lança erro.

### 4.4 CheckLimits (`application/check_limits.py`)
- Compara `ppm` calculado com `limit_ppm`; se exceder, envia alerta via `infrastructure.alerts.telegram_alert.send_alert`.
- Limite inicial vem de `Config.ALERT_LIMIT_PPM`; pode ser atualizado via API `/alert/limit`.

## 5. Infraestrutura – Servidor TCP
### 5.1 TCPListener (`infrastructure/tcp/tcp_listener.py`)
- Socket TCP síncrono com `threading`.
- `start()`: `bind` em `host:port`, `listen`, aceita conexões em loop; cada cliente vai para `_handle_client` em thread daemon.
- `_handle_client`: recebe bytes, acumula em buffer e separa por `\n` (NDJSON). Faz `json.loads` em cada linha, adiciona `timestamp_recepcao` se ausente, repassa para callback (`SensorManager.process_payload`). Loga erros de JSON e exceções genéricas. Fecha conexão ao sair.
- Não há reconexão automática; depende do cliente abrir nova conexão. Timeout não configurado (bloqueio padrão).

### 5.2 Formato do Payload (esperado do Raspberry Pi)
```json
{ "sensor_id": "<ID>", "sensor_type": "MQ4" | "DHT22", "raw_value": <int|obj>, "timestamp_recepcao": <opcional Unix s> }
```
- Legado aceito via adaptação em `run_backend.py`: `{ "sensor": "...", "valor": ... }` vira `sensor_id`/`raw_value` com `sensor_type="MQ4"`.
- Exemplo (cliente Raspberry com ADS1115 ganho 2/3): `{"sensor_id": "mq4_rpi", "sensor_type": "MQ4", "raw_value": 12345, "timestamp_recepcao": 1732912345, "seq": 1}` enviado linha a linha (`\n`).

### 5.3 Tratamento de Erros TCP
- Se conexão cai, thread `_handle_client` sai e fecha socket; servidor segue aceitando novos clientes.
- Sem retry/backoff automáticos no listener; clients devem reconectar.
- Sem timeout explicitado no `recv`; sem validação de schema além do `json.loads` e checagens no `SensorManager`.

## 6. Infraestrutura – Banco de Dados
### 6.1 Schema (SQLite)
- `readings`: `id INTEGER PK AUTOINCREMENT`, `sensor_id TEXT`, `sensor_type TEXT`, `timestamp INTEGER`, `data TEXT` (JSON serializado da leitura: raw, voltage, rs, ro, ppm, etc.).
- `calibrations`: `id INTEGER PK AUTOINCREMENT`, `sensor_id TEXT`, `ro_value REAL`, `timestamp INTEGER`, `gas_alvo TEXT`.
- `calibration_status`: `sensor_id TEXT PK`, `estado TEXT`, `inicio INTEGER`, `amostras INTEGER`.

### 6.2 Repositório (`infrastructure/db/sensor_repository.py`)
- Implementa `SensorRepositoryInterface` com `sqlite3` direto.
- Métodos: `get_sensor_ro`, `save_reading`, `save_calibration`, `get_last_readings`, `get_readings_by_range`, `get_all_sensors_status` (último R0 por sensor), `set_calibration_status`, `get_calibration_status`.
- `get_last_readings`/`get_readings_by_range` fazem `json.loads` do campo `data` e anexam `timestamp`; se JSON inválido, devolve `{raw_data: ...}`.

## 7. Infraestrutura – API REST
### 7.1 Framework e Bootstrap
- FastAPI em `infrastructure/api/api_backend.py`; instância global de `SQLiteSensorRepository` e `SensorManager`.
- CORS liberado para `*` (dev).
- Servidor sobe via `uvicorn.run(app, host=Config.TCP_HOST, port=8000)` em `run_backend.py`.

### 7.2 Endpoints
- `GET /status` → resumo de todos os sensores (`SensorManager.get_all_sensors_summary`).
- `GET /sensor/{sensor_id}/status` → status detalhado (inclui R0 e estado de calibração).
- `POST /sensor/{sensor_id}/calibrate/start` → inicia coleta de calibração (MQ4).
- `POST /sensor/{sensor_id}/calibrate/finalize` → finaliza, calcula e persiste novo R0.
- `GET /sensor/{sensor_id}/readings?limit=N` → últimas N leituras do sensor.
- `GET /sensor/{sensor_id}/readings/range?start=ts&end=ts` → leituras no intervalo (ts em segundos).
- `GET /alert/limit` → obtém limite de PPM.
- `POST /alert/limit` (body `{limite_ppm}`) → define novo limite e atualiza `SensorManager`.
- `GET /telegram/status` → retorna token/chat carregados em runtime.
- `POST /telegram/config` (body `{token, chat_id}`) → atualiza credenciais de alerta.

### 7.3 Modelos (Pydantic)
- Respostas e requests são dicionários simples; FastAPI infere pelo `response_model`/`payload` (não há classes Pydantic definidas).

## 8. Fluxo Completo de Dados
1. Raspberry Pi envia JSON newline-delimitado via TCP (`TCP_HOST:TCP_PORT`).
2. `TCPListener` recebe, agrega por linha, faz `json.loads` e injeta `timestamp_recepcao` se faltar; chama `SensorManager.process_payload`.
3. `SensorManager` valida campos, obtém/instancia sensor:
   - Se calibração ativa para o sensor: `CalibrateSensor.collect_calibration_sample` converte RAW→RS e armazena.
   - Caso normal: sensor de domínio processa `raw_value` (`MQ4`: RAW→V→RS→PPM; `DHT22`: valida temp/umidade).
4. `RegisterReading` persiste leitura em `readings` (JSON) e atualiza timestamp do sensor em memória.
5. Para `MQ4`, `CheckLimits` compara PPM com `limit_ppm`; se exceder, chama `send_alert` (Telegram).
6. Consultas/controle via API REST: status, leituras, ajuste de limite, início/fim de calibração e configuração do Telegram.

---
Use este README como referência rápida para manutenção, testes ou defesa do TCC.
