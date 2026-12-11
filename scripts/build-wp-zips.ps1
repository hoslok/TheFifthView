# Packages fifth-view-theme.zip and fifth-view-core.zip into dist/
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
if (!(Test-Path $Dist)) {
    New-Item -ItemType Directory -Path $Dist | Out-Null
}

$ThemeSrc = Join-Path $Root "wordpress\theme\fifth-view"
$PluginSrc = Join-Path $Root "wordpress\plugin\fifth-view-core"

$ThemeZip = Join-Path $Dist "fifth-view-theme.zip"
$PluginZip = Join-Path $Dist "fifth-view-core.zip"

if (Test-Path $ThemeZip) { Remove-Item $ThemeZip -Force }
if (Test-Path $PluginZip) { Remove-Item $PluginZip -Force }

Compress-Archive -Path $ThemeSrc -DestinationPath $ThemeZip
Compress-Archive -Path $PluginSrc -DestinationPath $PluginZip

Write-Host "Built: $ThemeZip"
Write-Host "Built: $PluginZip"
