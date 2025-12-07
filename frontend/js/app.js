// =======================
// CONFIGURACAO DO BACKEND
// =======================
const API_BASE = "http://127.0.0.1:8000";
let activeSensor = "MQ4-RPI"; // sensor padrao (ajuste conforme seu ID real)

// =======================
// UTILITARIOS
// =======================
const qs = sel => document.querySelector(sel);
const qsa = sel => document.querySelectorAll(sel);
const formatDate = ts => new Date(ts * 1000).toLocaleString("pt-BR");
const safePPM = ppm => ppm != null && !isNaN(ppm) ? Number(ppm).toFixed(2) : "0.00";

// =======================
// NAVEGACAO ENTRE ABAS
// =======================
qsa(".nav-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        qsa(".nav-btn").forEach(b => b.classList.remove("nav-btn--active"));
        btn.classList.add("nav-btn--active");
        qsa(".tab").forEach(tab => tab.classList.remove("tab--active"));
        qs(`#${btn.dataset.target}`).classList.add("tab--active");
    });
});

// =======================
// HISTORICO
// =======================
let grafico = null;
let ultimaConsulta = "recentes"; // 'recentes' ou 'intervalo'

function popularTabela(leituras) {
    const tbody = qs("#tbody-leituras");
    tbody.innerHTML = "";
    if (!leituras.length) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">Nenhuma leitura encontrada.</td></tr>';
        return;
    }
    leituras.forEach(item => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${formatDate(item.timestamp)}</td>
            <td>${item.sensor_id || activeSensor}</td>
            <td>${safePPM(item.ppm)}</td>
            <td>${item.raw_value ?? item.valor ?? item.raw ?? "-"}</td>
        `;
        tbody.appendChild(tr);
    });
}

function desenharGrafico(leituras) {
    const canvas = qs("#graficoPPM");
    const vazio = qs("#grafico-vazio");
    if (!canvas) return;

    if (!leituras.length) {
        if (grafico) {
            grafico.destroy();
            grafico = null;
        }
        if (vazio) vazio.classList.add("card__empty--visible");
        return;
    }

    if (vazio) vazio.classList.remove("card__empty--visible");
    if (grafico) grafico.destroy();

    grafico = new Chart(canvas, {
        type: "line",
        data: {
            labels: leituras.map(l => formatDate(l.timestamp)),
            datasets: [
                {
                    label: "PPM MQ4",
                    data: leituras.map(l => l.ppm ?? 0),
                    borderWidth: 2,
                    borderColor: "#3fa9f5",
                    backgroundColor: "rgba(63,169,245,0.3)",
                    tension: 0.2,
                    fill: true,
                    pointRadius: 3,
                    pointHoverRadius: 5,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    ticks: {
                        maxRotation: 0,
                        minRotation: 0,
                        maxTicksLimit: 6,
                        callback: function (value) {
                            const label = this.getLabelForValue(value);
                            // mostra apenas data/hora curta
                            return label.split(',')[0]; // exibe apenas data
                        }
                    }
                }
            },
            plugins: {
                tooltip: {
                    callbacks: {
                        title: items => {
                            const label = items[0].label || "";
                            return label;
                        },
                        label: item => {
                            const v = item.parsed.y ?? 0;
                            return `PPM: ${v.toFixed(3)}`;
                        }
                    }
                }
            }
        }
    });
}

async function carregarLeituras(sensorId = activeSensor) {
    const limit = qs("#select-limit").value;
    try {
        const r = await fetch(`${API_BASE}/sensor/${sensorId}/readings?limit=${limit}`);
        if (!r.ok) throw new Error("Falha ao buscar leituras");
        const dados = await r.json();
        const leituras = Array.isArray(dados) ? dados.slice().reverse() : [];
        popularTabela(leituras);
        desenharGrafico(leituras);
        ultimaConsulta = "recentes";
    } catch (e) {
        console.error(e);
        popularTabela([]);
        desenharGrafico([]);
    }
}

async function carregarLeiturasPorIntervalo(sensorId, startTs, endTs) {
    try {
        const r = await fetch(`${API_BASE}/sensor/${sensorId}/readings/range?start=${startTs}&end=${endTs}`);
        if (!r.ok) throw new Error("Falha ao buscar leituras no intervalo");
        const dados = await r.json();
        const leituras = Array.isArray(dados) ? dados : [];
        popularTabela(leituras);
        desenharGrafico(leituras);
        ultimaConsulta = "intervalo";
    } catch (e) {
        console.error(e);
        popularTabela([]);
        desenharGrafico([]);
    }
}

// =======================
// STATUS / CONFIGURACOES
// =======================
async function carregarStatus(sensorId = activeSensor) {
    try {
        const statusR = await fetch(`${API_BASE}/sensor/${sensorId}/status`);
        if (!statusR.ok) throw new Error("Falha ao buscar status");

        const statusData = await statusR.json();
        const calStatus = statusData.calibracao_status || {};

        qs('#cfg-limite-ppm').value = statusData.limite_ppm ?? "";
        qs('#cfg-ro-atual').value = statusData.ro_atual ? Number(statusData.ro_atual).toFixed(0) : 'N/A';
        qs('#cfg-calibracao-status').value = calStatus.estado || '-';

        const pill = qs('#cfg-status-pill');
        if (pill) {
            const ativo = !statusData.error;
            pill.textContent = ativo ? 'Ativo' : 'Inativo';
            pill.classList.toggle('pill--green', ativo);
        }
    } catch (e) {
        console.error(e);
    }
}

// =======================
// ACOES DE CONFIGURACAO
// =======================
qs('#btn-salvar-config').onclick = async () => {
    const limite = Number((qs('#cfg-limite-ppm').value || '').trim());
    if (!limite || limite <= 0) {
        qs('#cfg-calibracao-msg').textContent = 'Informe um limite maior que zero.';
        return;
    }
    try {
        const r = await fetch(`${API_BASE}/alert/limit`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ limite_ppm: limite })
        });
        qs('#cfg-calibracao-msg').textContent = r.ok
            ? 'Limite atualizado no backend.'
            : 'Falha ao atualizar limite.';
    } catch (e) {
        qs('#cfg-calibracao-msg').textContent = 'Erro ao salvar limite.';
    }
};

qs('#btn-calibrar-iniciar').onclick = async () => {
    qs('#cfg-calibracao-msg').textContent = 'Iniciando calibracao, aguarde...';
    const r = await fetch(`${API_BASE}/sensor/${activeSensor}/calibrate/start`, { method: "POST" });
    qs('#cfg-calibracao-msg').textContent = r.ok
        ? 'Calibracao iniciada! Deixe o sensor em ar limpo e finalize em 1 minuto.'
        : 'Erro ao iniciar calibracao. Verifique se o backend esta rodando.';
    carregarStatus(activeSensor);
};

qs('#btn-calibrar-finalizar').onclick = async () => {
    qs('#cfg-calibracao-msg').textContent = 'Finalizando calibracao, aguarde...';
    const r = await fetch(`${API_BASE}/sensor/${activeSensor}/calibrate/finalize`, { method: "POST" });
    if (r.ok) {
        const data = await r.json();
        qs('#cfg-calibracao-msg').textContent = data.message || 'Calibracao finalizada.';
        carregarStatus(activeSensor);
    } else {
        qs('#cfg-calibracao-msg').textContent = 'Erro ao finalizar calibracao (verifique se foi iniciada).';
    }
};

qs('#btn-telegram-carregar').onclick = async () => {
    try {
        const r = await fetch(`${API_BASE}/telegram/status`);
        if (!r.ok) throw new Error("fail");
        const data = await r.json();
        qs('#telegram-token').value = data.token || '';
        qs('#telegram-chatid').value = data.chat_id || '';
        qs('#cfg-telegram-msg').textContent = 'Config carregada.';
    } catch {
        qs('#cfg-telegram-msg').textContent = 'Erro ao carregar config.';
    }
};

qs('#form-telegram').onsubmit = async e => {
    e.preventDefault();
    const payload = {
        token: (qs('#telegram-token').value || '').trim(),
        chat_id: (qs('#telegram-chatid').value || '').trim()
    };
    try {
        const r = await fetch(`${API_BASE}/telegram/config`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        qs('#cfg-telegram-msg').textContent = r.ok
            ? 'Configuração do Telegram salva.'
            : 'Erro ao salvar configuração do Telegram.';
    } catch {
        qs('#cfg-telegram-msg').textContent = 'Erro ao salvar configuração do Telegram.';
    }
};

// Historico controls
eqs = selector => Array.from(document.querySelectorAll(selector));
eqs('#btn-load-leituras').forEach(btn => btn.onclick = () => carregarLeituras(activeSensor));
qs('#select-limit').onchange = () => carregarLeituras(activeSensor);

// Selecao de sensor
qsa('.sensor-item').forEach(btn => {
    btn.addEventListener('click', () => {
        qsa('.sensor-item').forEach(b => b.classList.remove('sensor-item--active'));
        btn.classList.add('sensor-item--active');
        activeSensor = btn.dataset.sensor;
        carregarStatus(activeSensor);
        carregarLeituras(activeSensor);
    });
});

// Modal de intervalo
const modal = qs('#modal-range');
const openRangeBtn = qs('#btn-range');
const closeRangeBtn = qs('#modal-range-close');
const cancelRangeBtn = qs('#modal-range-cancel');
const applyRangeBtn = qs('#modal-range-apply');
const rangeMsg = qs('#range-msg');

function abrirModal() {
    if (!modal) return;
    modal.classList.add('modal--open');
    modal.setAttribute('aria-hidden', 'false');
    rangeMsg.textContent = '';
}

function fecharModal() {
    if (!modal) return;
    modal.classList.remove('modal--open');
    modal.setAttribute('aria-hidden', 'true');
}

openRangeBtn?.addEventListener('click', abrirModal);
closeRangeBtn?.addEventListener('click', fecharModal);
cancelRangeBtn?.addEventListener('click', fecharModal);

applyRangeBtn?.addEventListener('click', () => {
    const date = (qs('#range-date').value || '').trim();
    const start = (qs('#range-start').value || '').trim();
    const end = (qs('#range-end').value || '').trim();

    if (!date || !start || !end) {
        rangeMsg.textContent = 'Preencha data, hora inicio e hora fim.';
        return;
    }

    const startDate = new Date(`${date}T${start}:00`);
    const endDate = new Date(`${date}T${end}:00`);
    if (isNaN(startDate.getTime()) || isNaN(endDate.getTime())) {
        rangeMsg.textContent = 'Data ou hora inválidas.';
        return;
    }
    if (startDate.getTime() > endDate.getTime()) {
        rangeMsg.textContent = 'Hora inicial deve ser menor que a final.';
        return;
    }

    const startTs = Math.floor(startDate.getTime() / 1000);
    const endTs = Math.floor(endDate.getTime() / 1000);
    rangeMsg.textContent = 'Buscando...';
    carregarLeiturasPorIntervalo(activeSensor, startTs, endTs).then(() => {
        rangeMsg.textContent = '';
        fecharModal();
    }).catch(() => {
        rangeMsg.textContent = 'Erro ao buscar intervalo.';
    });
});

// =======================
// INICIALIZACAO
// =======================
carregarStatus(activeSensor);
carregarLeituras(activeSensor);
