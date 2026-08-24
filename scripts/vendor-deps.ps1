# SPDX-License-Identifier: MIT
# Copyright (c) 2026 pond41jp
# Fetch an official MSVC embeddable CPython plus rawpy/numpy wheels.
# GIMP's bundled Python is MinGW, so those wheels cannot be imported in-process.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Plugin = Join-Path $Root "plug-ins\file-dng"
$Vendor = Join-Path $Plugin "vendor"
$Runtime = Join-Path $Plugin "runtime"
$WheelDir = Join-Path $Root ".wheels"
$PythonVersion = "3.14.4"
$EmbedUrl = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
$EmbedZip = Join-Path $WheelDir "python-$PythonVersion-embed-amd64.zip"

New-Item -ItemType Directory -Force -Path $Vendor, $Runtime, $WheelDir | Out-Null
Get-ChildItem $WheelDir -Filter *.whl -ErrorAction SilentlyContinue | Remove-Item -Force
Get-ChildItem $Vendor -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
Get-ChildItem $Runtime -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

Write-Host "Downloading embeddable CPython $PythonVersion..."
Invoke-WebRequest -Uri $EmbedUrl -OutFile $EmbedZip

Write-Host "Extracting runtime to $Runtime"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($EmbedZip, $Runtime)

$Pth = Get-ChildItem $Runtime -Filter "python*._pth" | Select-Object -First 1
if ($Pth) {
    $lines = Get-Content $Pth.FullName
    $lines = $lines | ForEach-Object {
        if ($_ -match '^#\s*import site') { "import site" } else { $_ }
    }
    Set-Content -Path $Pth.FullName -Value $lines
}

Write-Host "Downloading rawpy and numpy wheels for Python 3.14 / win_amd64..."
python -m pip download rawpy numpy `
    --dest $WheelDir `
    --python-version 314 `
    --platform win_amd64 `
    --implementation cp `
    --abi cp314 `
    --only-binary=:all:

Get-ChildItem $WheelDir -Filter *.whl | ForEach-Object {
    Write-Host "Extracting $($_.Name)"
    [System.IO.Compression.ZipFile]::ExtractToDirectory($_.FullName, $Vendor)
}

foreach ($pkg in @("rawpy", "numpy")) {
    $pkgPath = Join-Path $Vendor $pkg
    if (-not (Test-Path $pkgPath)) {
        throw "Expected package folder missing after extract: $pkgPath"
    }
}

$RuntimePython = Join-Path $Runtime "python.exe"
if (-not (Test-Path $RuntimePython)) {
    throw "Embeddable python.exe was not extracted to $Runtime"
}

Write-Host "Vendor packages extracted to $Vendor"
Write-Host "MSVC CPython runtime extracted to $Runtime"
