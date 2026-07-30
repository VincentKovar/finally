# Stop and remove the FinAlly container (PLAN.md §11). Does NOT remove the
# `db/` volume mount, so data persists across restarts. Idempotent.
$ErrorActionPreference = "Stop"

$ContainerName = "finally"

$existing = docker ps -a --format "{{.Names}}" | Select-String -Pattern "^$ContainerName$"
if ($existing) {
    Write-Host "Stopping and removing '$ContainerName'..."
    docker rm -f $ContainerName | Out-Null
    Write-Host "Stopped."
} else {
    Write-Host "'$ContainerName' is not running."
}
