$ErrorActionPreference = 'Stop'
$root = Join-Path $env:USERPROFILE 'NexusAI'
function Ready($url) { try { $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3; return ($r.StatusCode -eq 200) } catch { return $false } }
function Wait-Web($url, $name, $seconds) {
    $end = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $end) { if (Ready $url) { Write-Host "$name ready" -ForegroundColor Green; return }; Start-Sleep 2 }
    throw "$name did not become ready. Check its terminal."
}
function DockerReady { & docker info --format '{{.ServerVersion}}' 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) }
try {
    $backend = Join-Path $root 'backend'
    $frontend = Join-Path $root 'frontend'
    $python = Join-Path $backend 'venv\Scripts\python.exe'
    if (!(Test-Path $python) -or !(Test-Path (Join-Path $frontend 'package.json'))) { throw 'NexusAI project or virtual environment not found.' }
    Write-Host 'Starting Shashwat's AI...' -ForegroundColor Cyan
    if (!(Ready 'http://127.0.0.1:11434/api/tags')) {
        $ollama = (Get-Command ollama.exe).Source
        Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Minimized
    }
    Wait-Web 'http://127.0.0.1:11434/api/tags' 'Ollama' 90
    if (!(DockerReady)) {
        $paths = @("$env:ProgramFiles\Docker\Docker\Docker Desktop.exe", "$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe", "$env:LOCALAPPDATA\Programs\Docker\Docker\Docker Desktop.exe")
        $desktop = $paths | Where-Object { Test-Path $_ } | Select-Object -First 1
        if ($desktop) { Start-Process -FilePath $desktop } else { Write-Host 'Open Docker Desktop manually from Start menu.' -ForegroundColor Yellow }
        $end = (Get-Date).AddMinutes(3)
        while (!(DockerReady)) { if ((Get-Date) -gt $end) { throw 'Docker is not ready.' }; Start-Sleep 4 }
    }
    Write-Host 'Docker ready' -ForegroundColor Green
    if (!(Ready 'http://127.0.0.1:8000/health')) {
        Start-Process -FilePath $python -WorkingDirectory $backend -ArgumentList '-m uvicorn main:app --host 127.0.0.1 --port 8000'
    }
    Wait-Web 'http://127.0.0.1:8000/health' 'Backend' 90
    if (!(Ready 'http://localhost:5173')) {
        Start-Process -FilePath 'cmd.exe' -WorkingDirectory $frontend -ArgumentList '/k npm.cmd run dev -- --host localhost --port 5173 --strictPort'
    }
    Wait-Web 'http://localhost:5173' 'Frontend' 90
    Start-Process 'http://localhost:5173'
    Write-Host 'Shashwat's AI is ready.' -ForegroundColor Green
} catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 }
