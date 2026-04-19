param(
    [string]$OutFile = "ops/mongo/mongo-keyfile"
)

$targetPath = Resolve-Path "." | ForEach-Object { Join-Path $_ $OutFile }
$targetDir = Split-Path -Path $targetPath -Parent

if (-not (Test-Path $targetDir)) {
    New-Item -Path $targetDir -ItemType Directory -Force | Out-Null
}

$bytes = New-Object byte[] 768
[System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
$secret = [Convert]::ToBase64String($bytes)

[System.IO.File]::WriteAllText($targetPath, $secret)

Write-Host "Mongo keyfile generated at: $targetPath"
Write-Host "Set permissions for Docker bind mount if needed."
