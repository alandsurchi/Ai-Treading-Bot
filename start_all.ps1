$ErrorActionPreference = "Stop"
$ProjectRoot = "c:\Users\aland\Desktop\Ai Traeding bot"
$VenvScripts = Join-Path $ProjectRoot ".venv\Scripts"
$Uvicorn = Join-Path $VenvScripts "uvicorn.exe"
$Celery = Join-Path $VenvScripts "celery.exe"
$Alembic = Join-Path $VenvScripts "alembic.exe"

function Test-DockerEngine {
    try {
        docker ps 2>&1 | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

Set-Location $ProjectRoot

Write-Host "Checking Docker Engine..."
if (-not (Test-DockerEngine)) {
    Write-Host ""
    Write-Host "Docker is not running. Start Docker Desktop and wait until it shows 'Engine running', then run this script again." -ForegroundColor Yellow
    Write-Host "Without Docker, Postgres/Redis/Qdrant are unavailable and the API will not work fully." -ForegroundColor Yellow
    exit 1
}

Write-Host "Starting Docker containers (Postgres, Redis, Qdrant)..."
docker compose up -d postgres redis qdrant

Write-Host "Waiting 8 seconds for databases to initialize..."
Start-Sleep -Seconds 8

$env:VIRTUAL_ENV = Join-Path $ProjectRoot ".venv"
$env:PATH = "$VenvScripts;$env:PATH"

Write-Host "Running database migrations..."
Set-Location (Join-Path $ProjectRoot "backend")
& $Alembic upgrade head

Write-Host "Starting API server (http://localhost:8000)..."
$api = Start-Process -FilePath $Uvicorn -ArgumentList @("app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000") -WorkingDirectory (Join-Path $ProjectRoot "backend") -PassThru -WindowStyle Minimized

Write-Host "Starting Celery worker (-P solo for Windows)..."
$worker = Start-Process -FilePath $Celery -ArgumentList @("-A", "app.core.celery_app", "worker", "--loglevel=info", "-P", "solo") -WorkingDirectory (Join-Path $ProjectRoot "backend") -PassThru -WindowStyle Minimized

Write-Host "Starting Celery beat..."
$beat = Start-Process -FilePath $Celery -ArgumentList @("-A", "app.core.celery_app", "beat", "--loglevel=info") -WorkingDirectory (Join-Path $ProjectRoot "backend") -PassThru -WindowStyle Minimized

Write-Host "Starting frontend (http://localhost:3000)..."
Set-Location (Join-Path $ProjectRoot "frontend_web")
$fe = Start-Process -FilePath "npm.cmd" -ArgumentList @("run", "dev") -WorkingDirectory (Join-Path $ProjectRoot "frontend_web") -PassThru -WindowStyle Minimized

Write-Host ""
Write-Host "================================================================" -ForegroundColor Green
Write-Host "Started (minimized windows): API, Celery worker, Celery beat, Next.js dev." -ForegroundColor Green
Write-Host "API:      http://localhost:8000   (docs: /docs)" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Green
Write-Host "Stop Docker:  docker compose down" -ForegroundColor Cyan
Write-Host "Stop workers: close the minimized windows or Task Manager -> uvicorn / celery / node" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Green
