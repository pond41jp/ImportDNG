# SPDX-License-Identifier: MIT
# Copyright (c) 2026 pond41jp
# Copy the DNG loader into GIMP's user plug-ins folder.
# This GIMP install is 3.2.x, so the default destination is %APPDATA%\GIMP\3.2.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Source = Join-Path $Root "plug-ins\file-dng"
$Vendor = Join-Path $Source "vendor\rawpy"
$Runtime = Join-Path $Source "runtime\python.exe"

if (-not (Test-Path (Join-Path $Source "file-dng.py"))) {
    throw "Plugin source not found: $Source\file-dng.py"
}
if (-not (Test-Path $Vendor) -or -not (Test-Path $Runtime)) {
    throw "Vendor packages or the bundled CPython runtime are missing. Run scripts\vendor-deps.ps1 first."
}

$GimpUser = Join-Path $env:APPDATA "GIMP"
if (-not (Test-Path $GimpUser)) {
    throw "GIMP user directory not found: $GimpUser"
}

$Versions = Get-ChildItem $GimpUser -Directory |
    Where-Object { $_.Name -match '^3(\.\d+)?$' } |
    Sort-Object { [version]($_.Name + $(if ($_.Name -match '^\d+$') { '.0' } else { '' })) } -Descending

if (-not $Versions) {
    throw "No GIMP 3.x user directory found under $GimpUser"
}

foreach ($verDir in $Versions) {
    $Dest = Join-Path $verDir.FullName "plug-ins\file-dng"
    New-Item -ItemType Directory -Force -Path (Split-Path $Dest -Parent) | Out-Null
    if (Test-Path $Dest) {
        Remove-Item -Recurse -Force $Dest
    }
    Copy-Item -Recurse -Force $Source $Dest
    Write-Host "Installed to $Dest"
}

Write-Host "Restart GIMP, then open a .dng file with File > Open."
