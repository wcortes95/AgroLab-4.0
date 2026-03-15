# Script de Inicio de AgroLab 4.0 (Unificado para Despliegue)

Write-Host "Iniciando AgroLab 4.0 (Modo Unificado)..." -ForegroundColor Green

# 1. Limpiar puerto previo para evitar conflictos
$port = 8000
$processes = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($processes) {
    foreach ($procId in $processes) {
        Write-Host "Cerrando proceso previo en puerto $port..." -ForegroundColor Yellow
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

# 2. Iniciar App Unificada (Backend + Frontend)
Write-Host "Iniciando Servidor en puerto $port..." -ForegroundColor Gray
# Ejecutar desde la raíz para que las rutas de static files funcionen correctamente
Start-Process python -ArgumentList "-m uvicorn backend.backend:app --host 0.0.0.0 --port $port" `
    -WorkingDirectory $PSScriptRoot `
    -WindowStyle Hidden

# 3. Esperar a que el servicio esté listo
Write-Host "Verificando disponibilidad del sistema..." -ForegroundColor Cyan
$ready = $false
$max_retries = 15
$retry_count = 0
while (-not $ready -and $retry_count -lt $max_retries) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$port/" -UseBasicParsing -TimeoutSec 1 -ErrorAction Stop
        $ready = $true
    } catch {
        $retry_count++
        Start-Sleep -Seconds 1
    }
}

if ($ready) {
    Write-Host "¡Sistema listo! Abriendo AgroLab en el navegador..." -ForegroundColor Green
    # 4. Abrir el navegador por defecto
    Start-Process "http://127.0.0.1:$port"
} else {
    Write-Host "Error: El servidor no respondió a tiempo." -ForegroundColor Red
}
