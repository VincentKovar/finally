# Build (if needed) and run the FinAlly Docker container (PLAN.md §11).
# Idempotent: safe to run multiple times. Pass -Build to force a rebuild.
param(
    [switch]$Build,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$ImageName = "finally"
$ContainerName = "finally"
$Port = 8000

if (-not (Test-Path ".env")) {
    Write-Warning ".env not found. Copy .env.example to .env and set OPENROUTER_API_KEY."
}

New-Item -ItemType Directory -Force -Path "db" | Out-Null

$imageExists = docker image inspect $ImageName 2>$null
if ($Build -or -not $imageExists) {
    Write-Host "Building $ImageName image..."
    docker build -t $ImageName .
}

$existing = docker ps -a --format "{{.Names}}" | Select-String -Pattern "^$ContainerName$"
if ($existing) {
    Write-Host "Removing existing '$ContainerName' container..."
    docker rm -f $ContainerName | Out-Null
}

Write-Host "Starting $ContainerName..."
docker run -d `
    --name $ContainerName `
    -p "${Port}:8000" `
    -v "${PWD}\db:/app/db" `
    --env-file .env `
    $ImageName

Write-Host "FinAlly is starting at http://localhost:$Port"

if (-not $NoBrowser) {
    Start-Sleep -Seconds 1
    Start-Process "http://localhost:$Port"
}
