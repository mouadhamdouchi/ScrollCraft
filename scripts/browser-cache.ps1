# Reuse matching, already installed browsers on repair or offline test machines.
# Playwright makes the final decision about which downloads are still required.
function Copy-ScrollCraftBrowsers {
    param([string]$Runtime,[string]$Source)
    if (-not $Source -or -not (Test-Path -LiteralPath $Source -PathType Container)) { return }
    $manifest = Join-Path $Runtime 'python\Lib\site-packages\playwright\driver\package\browsers.json'
    $versions = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    $dest = Join-Path $Runtime 'browsers'
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    foreach ($browser in $versions.browsers) {
        if ($browser.name -notin @('chromium-headless-shell','webkit','ffmpeg','winldd')) { continue }
        $name = $browser.name.Replace('-','_') + '-' + $browser.revision
        $from = Join-Path $Source $name
        if (Test-Path -LiteralPath "$from\INSTALLATION_COMPLETE") {
            Assert-DirectChild $Source $from
            Write-Host "Reusing $name"
            Copy-Item -LiteralPath $from -Destination "$dest\$name" -Recurse
        }
    }
}
