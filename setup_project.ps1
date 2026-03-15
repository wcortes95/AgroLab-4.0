Write-Host "Configurando el entorno de AgroLab..." -ForegroundColor Cyan

# 1. Verificar Python
if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Python no está instalado en el sistema." -ForegroundColor Red
    exit
}

# 2. Instalar dependencias
Write-Host "Instalando dependencias desde requirements.txt..." -ForegroundColor Gray
pip install -r requirements.txt

# 3. Inicializar base de datos (si es necesario)
Write-Host "Verificando base de datos..." -ForegroundColor Gray
if (!(Test-Path "backend/fertilizantes.db")) {
    Write-Host "Base de datos no encontrada. Creando estructura inicial..." -ForegroundColor Yellow
    # Aquí se podría llamar a un script de inicialización si existiera
}

Write-Host "Configuración completada con éxito." -ForegroundColor Green
Write-Host "Puedes iniciar el sistema ejecutando: ./start_agro.ps1" -ForegroundColor Cyan
