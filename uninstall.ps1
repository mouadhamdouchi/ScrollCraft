#requires -Version 5.1
[CmdletBinding(SupportsShouldProcess)]
param([switch]$KeepCache)
. "$PSScriptRoot\scripts\common.ps1"
$state = Get-ScrollCraftReceipt
if (-not $state) {
    Write-Host 'No managed ScrollCraft installation found for this user.'
    return
}
Assert-DirectChild $homeDir $runtime
Assert-DirectChild $homeDir $receipt
$cache = Join-Path $homeDir 'cache'
Assert-DirectChild $homeDir $cache
if (-not $PSCmdlet.ShouldProcess($homeDir,'Remove the managed runtime, skills and installation record')) { return }
$managed = @()
foreach ($name in $names) {
    $target = Join-Path $skillRoot $name
    Assert-DirectChild $skillRoot $target
    if (-not (Test-Path -LiteralPath $target)) { continue }
    if ((Get-TreeHash $target) -ne $state.skills.$name) {
        throw "Modified skill preserved. Move $target out of the skill directory before uninstalling."
    }
    $managed += $target
}

foreach ($target in $managed) {
    Assert-DirectChild $skillRoot $target
    Remove-Item -LiteralPath $target -Recurse -Force
}
if (Test-Path -LiteralPath $runtime) {
    Assert-DirectChild $homeDir $runtime
    Remove-Item -LiteralPath $runtime -Recurse -Force
}
if (-not $KeepCache -and (Test-Path -LiteralPath $cache)) {
    foreach ($asset in (Get-Content -LiteralPath "$project\config\assets.json" -Raw | ConvertFrom-Json)) {
        $item = Join-Path $cache $asset.file
        Assert-DirectChild $cache $item
        if ((Test-Path -LiteralPath $item -PathType Leaf) -and (Get-FileHash -LiteralPath $item).Hash -eq $asset.sha256) {
            Remove-Item -LiteralPath $item -Force
        }
    }
    if (-not (Get-ChildItem -LiteralPath $cache -Force)) { Remove-Item -LiteralPath $cache }
}
Remove-Item -LiteralPath $receipt
if (-not (Get-ChildItem -LiteralPath $homeDir -Force)) { Remove-Item -LiteralPath $homeDir }
Write-Host 'Removed the ScrollCraft installation. Source projects, backups, checkout and video jobs were left alone.'
