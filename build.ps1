param([string]$Python = "python")
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & $Python -m zipfile -c payload76.zip start76.py panel.py web.py watch.py personal.py trainer.py vision.py index.html app.js style.css
    if ($LASTEXITCODE) {throw "Python zip failed"}
    & "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /codepage:65001 /r:System.IO.Compression.dll /resource:payload76.zip,payload /out:LikeRunner-local.exe Launch76.cs
    if ($LASTEXITCODE) {throw "Compiler failed"}
} finally {Pop-Location}

