Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent
$codexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
if (-not [IO.Path]::IsPathRooted($codexDir)) { throw 'CODEX_HOME must be absolute.' }
$skillRoot = [IO.Path]::GetFullPath((Join-Path $codexDir 'skills'))
$homeDir = [IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA 'ScrollCraft'))
$runtime = Join-Path $homeDir 'runtime'
$receipt = Join-Path $homeDir 'installation.json'
$names = @('cinematic-film','frame-capture','site-check','website-storytelling')
$stamp = [guid]::NewGuid().ToString('N').Substring(0,10)

function Assert-DirectChild {
    param([string]$ParentPath,[string]$ChildPath)
    $parent = [IO.Path]::GetFullPath($ParentPath).TrimEnd('\')
    $child = [IO.Path]::GetFullPath($ChildPath).TrimEnd('\')
    if ([IO.Path]::GetDirectoryName($child) -ne $parent) {
        throw "Unsafe path outside $parent"
    }
    foreach ($p in @($parent,$child)) {
        if ((Test-Path -LiteralPath $p) -and ((Get-Item -Force -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing to follow a junction or symbolic link at $p"
        }
    }
}

function Get-TreeHash {
    param([string]$Directory)
    $lines = foreach ($file in (Get-ChildItem -File -Recurse -Force -LiteralPath $Directory | Sort-Object FullName)) {
        if ($file.FullName -match '\\__pycache__\\[^\\]+\.pyc$') { continue }
        if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link $file" }
        $relative = $file.FullName.Substring($Directory.Length)
        $relative + ' ' + (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($lines -join '|')))).Replace('-','')
    } finally { $sha.Dispose() }
}

function Get-ScrollCraftReceipt {
    if (Test-Path -LiteralPath $receipt) {
        $state = Get-Content -LiteralPath $receipt -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($state.id -ne 'ScrollCraft-v1' -or $state.skillRoot -ne $skillRoot) {
            throw 'Unexpected installation record. Check CODEX_HOME and LOCALAPPDATA.'
        }
        return $state
    }
}

function Test-ScrollCraftRuntime {
    param([string]$Directory)
    $python = Join-Path $Directory 'python\python.exe'
    Invoke-Checked $python @('-I','-X','utf8',"$project\scripts\doctor.py",$Directory)
}
