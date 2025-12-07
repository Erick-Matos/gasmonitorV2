$ErrorActionPreference = "Stop"

# Caminho do repositório (pasta atual)
$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $repoRoot

# Porta da API (backend FastAPI + TCP em thread separada)
$apiHost = "127.0.0.1"
$apiPort = 8000

# Porta do servidor estático para o frontend
$frontPort = 5500
$frontDir = Join-Path $repoRoot "frontend"

Write-Host "Iniciando backend (FastAPI + TCP)..." -ForegroundColor Cyan
$backend = Start-Process -FilePath "python" -ArgumentList "run_backend.py" -WorkingDirectory $repoRoot -PassThru

Start-Sleep -Seconds 2
Write-Host ("Backend rodando em http://{0}:{1}" -f $apiHost, $apiPort) -ForegroundColor Green

Write-Host "Servindo frontend estatico em http://127.0.0.1:$frontPort ..." -ForegroundColor Cyan
$frontend = Start-Process -FilePath "python" -ArgumentList "-m http.server $frontPort" -WorkingDirectory $frontDir -PassThru

Write-Host "`nProcessos em execução:"
Write-Host " Backend PID:  $($backend.Id)"
Write-Host " Frontend PID: $($frontend.Id)"
Write-Host "`nFeche as janelas ou use Stop-Process <PID> para encerrar."
