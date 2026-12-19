#requires -Version 5.1
[CmdletBinding()]
param([switch]$Repair,[switch]$BackupExisting)
. "$PSScriptRoot\scripts\common.ps1"
. "$PSScriptRoot\scripts\browser-cache.ps1"
. "$PSScriptRoot\scripts\dependencies.ps1"
if (($env:OS -ne 'Windows_NT') -or -not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'ScrollCraft requires 64-bit PowerShell on Windows x64.'
}
foreach ($tool in 'tar.exe','curl.exe') {
    if (-not (Test-Path "$env:SystemRoot\System32\$tool")) { throw "Missing Windows tool $tool" }
}
New-Item -ItemType Directory -Path $skillRoot,$homeDir -Force | Out-Null
Assert-DirectChild $homeDir $runtime
Assert-DirectChild $homeDir "$homeDir\cache"
$old = Get-ScrollCraftReceipt
if ((Test-Path -LiteralPath $runtime) -and -not $old) { throw 'Unmanaged runtime in the installation path.' }
$hashes = [ordered]@{}
$save = @()
foreach ($name in $names) {
    $target = Join-Path $skillRoot $name
    Assert-DirectChild $skillRoot $target
    $hashes[$name] = Get-TreeHash "$project\skills\$name"
    if (Test-Path -LiteralPath $target) {
        if (-not $old -or (Get-TreeHash $target) -ne $old.skills.$name) {
            if (-not $BackupExisting) { throw "Existing or locally modified skill at $target. Use -BackupExisting to preserve and replace it." }
            $save += $name
        }
    }
}
$configHash = Get-TreeHash "$project\config"
$rebuild = $Repair -or -not $old -or ($old.configHash -ne $configHash) -or -not (Test-Path -LiteralPath $runtime)
$staging = Join-Path $homeDir "stage-$stamp"
$previous = Join-Path $homeDir "previous-$stamp"
$backupRoot = Join-Path $codexDir "ScrollCraft-backup-$stamp"
$completed = @()
$switched = $false
if ($rebuild) {
    Install-ScrollCraftDependencies $staging "$project\config" "$homeDir\cache"
    Test-ScrollCraftRuntime $staging
} else {
    Test-ScrollCraftRuntime $runtime
}
# Move managed folders only after the private runtime passes its smoke test.
Assert-DirectChild $codexDir $backupRoot
New-Item -ItemType Directory -Path $backupRoot | Out-Null
try {
    if ($rebuild) {
        if (Test-Path -LiteralPath $runtime) {
            Assert-DirectChild $homeDir $previous
            Move-Item -LiteralPath $runtime -Destination $previous
        }
        Move-Item -LiteralPath $staging -Destination $runtime
        $switched = $true
    }
    foreach ($name in $names) {
        $target = Join-Path $skillRoot $name
        if (Test-Path -LiteralPath $target) {
            Move-Item -LiteralPath $target -Destination "$backupRoot\$name"
        }
        $completed += $name
        Copy-Item -Recurse -LiteralPath "$project\skills\$name" -Destination $target
        if ((Get-TreeHash $target) -ne $hashes[$name]) { throw "Skill verification failed for $name" }
    }
    $record = [ordered]@{id='ScrollCraft-v1'; skillRoot=$skillRoot; configHash=$configHash; skills=$hashes}
    $record | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$receipt.$stamp" -Encoding UTF8
    Move-Item -LiteralPath "$receipt.$stamp" -Destination $receipt -Force
} catch {
    foreach ($name in $completed) {
        $target = Join-Path $skillRoot $name
        Assert-DirectChild $skillRoot $target
        if (Test-Path -LiteralPath $target) {
            Move-Item -LiteralPath $target -Destination "$backupRoot\failed-$name"
        }
        if (Test-Path -LiteralPath "$backupRoot\$name") {
            Move-Item -LiteralPath "$backupRoot\$name" -Destination $target
        }
    }
    if ($switched) { Move-Item -LiteralPath $runtime -Destination $staging }
    if (Test-Path -LiteralPath $previous) { Move-Item -LiteralPath $previous -Destination $runtime }
    throw
}
if ($save.Count) {
    Write-Host "Original skills preserved in $backupRoot"
} else {
    Assert-DirectChild $codexDir $backupRoot
    Remove-Item -LiteralPath $backupRoot -Recurse -Force
}
if (Test-Path -LiteralPath $previous) {
    Assert-DirectChild $homeDir $previous
    Remove-Item -LiteralPath $previous -Recurse -Force
}
Write-Host "Installed four skills under $skillRoot"
Write-Host 'Start a new Codex turn and type $website-storytelling followed by your URL or project path.'
