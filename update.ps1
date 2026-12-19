#requires -Version 5.1
[CmdletBinding()]
param([switch]$FromCheckout, [switch]$BackupExisting)
$ErrorActionPreference = 'Stop'
if (-not $FromCheckout) {
    $git = (Get-Command git.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $url = & $git -C $PSScriptRoot remote get-url origin
    if ($LASTEXITCODE -or $url -notmatch '^(https://github\.com/|git@github\.com:)mouadhamdouchi/ScrollCraft(\.git)?$') {
        throw 'Expected the ScrollCraft origin. For a reviewed local copy, use -FromCheckout.'
    }
    $branch = & $git -C $PSScriptRoot branch --show-current
    if ($LASTEXITCODE -or $branch -ne 'main') { throw 'Switch the checkout to main before updating.' }
    $dirty = & $git -C $PSScriptRoot status --porcelain
    if ($LASTEXITCODE -or $dirty) { throw 'Preserve local checkout changes before updating.' }
    & $git -C $PSScriptRoot pull --ff-only origin main
    if ($LASTEXITCODE) { throw 'Could not fast-forward main. Check GitHub access and local commits.' }
}
& "$PSScriptRoot\install.ps1" -BackupExisting:$BackupExisting
