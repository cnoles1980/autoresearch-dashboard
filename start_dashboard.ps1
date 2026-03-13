param(
    [switch]$Background,
    [string]$RepoRoot = ""
)

$root = Split-Path -Parent $PSCommandPath
$serverScript = Join-Path $root "server.py"
if (-not $RepoRoot) {
    Write-Host "You need to pass -RepoRoot pointing at your own autoresearch repo."
    Write-Host "Example:"
    Write-Host "powershell -ExecutionPolicy Bypass -File .\\start_dashboard.ps1 -RepoRoot C:\\path\\to\\your\\repo"
    exit 1
}

if ($Background) {
    $process = Start-Process `
        -FilePath "py" `
        -ArgumentList @("-3.12", $serverScript, "--repo-root", $RepoRoot) `
        -WorkingDirectory $root `
        -PassThru
    Write-Host "Autoresearch dashboard started in background."
    Write-Host "PID: $($process.Id)"
    Write-Host "Open: http://127.0.0.1:8765"
    Write-Host "Repo root: $RepoRoot"
    exit 0
}

Write-Host "Starting autoresearch dashboard..."
Write-Host "Open: http://127.0.0.1:8765"
Write-Host "Repo root: $RepoRoot"
py -3.12 $serverScript --repo-root $RepoRoot
