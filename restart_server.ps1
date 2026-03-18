# Kill OLD processes on port 8095, then start server with latest code
# Run: .\restart_server.ps1

$port = 8095
Write-Host "Finding processes on port $port..."
try {
    $conns = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    $pids = $conns.OwningProcess | Sort-Object -Unique
    foreach ($p in $pids) {
        Write-Host "Stopping PID $p"
        Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
    }
} catch { Write-Host "Note: $($_.Exception.Message)" }

Start-Sleep -Seconds 2
Set-Location $PSScriptRoot
Write-Host "Starting server on port $port..."
python run.py
