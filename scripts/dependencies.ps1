# All tools stay under the caller's private runtime directory.
function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE." }
}

function Get-VerifiedAsset {
    param($Asset, [string]$Cache)
    $path = Join-Path $Cache $Asset.file
    if ((Test-Path -LiteralPath $path -PathType Leaf) -and
        ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -eq $Asset.sha256)) { return $path }
    Write-Host "Downloading $($Asset.file)"
    $part = "$path.$([guid]::NewGuid().ToString('N')).part"
    Invoke-Checked "$env:SystemRoot\System32\curl.exe" @(
        '--fail','--silent','--show-error','--location','--proto','=https','--proto-redir','=https',
        '--retry','3','--connect-timeout','30','--output',$part,$Asset.url
    )
    if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $Asset.sha256) {
        throw "SHA-256 mismatch for $($Asset.file). Refusing to run or extract the download."
    }
    Move-Item -LiteralPath $part -Destination $path -Force
    return $path
}

function Install-ScrollCraftDependencies {
    param([string]$Runtime, [string]$Config, [string]$Cache)
    New-Item -ItemType Directory -Force -Path $Runtime,$Cache,"$Runtime\bin","$Runtime\voice" | Out-Null
    $tar = "$env:SystemRoot\System32\tar.exe"
    foreach ($asset in (Get-Content -LiteralPath "$Config\assets.json" -Raw | ConvertFrom-Json)) {
        $archive = Get-VerifiedAsset $asset $Cache
        switch ($asset.file) {
            'python.tar.gz' {
                Invoke-Checked $tar @('-xf',$archive,'-C',$Runtime)
            }
            'node.zip' {
                New-Item -ItemType Directory -Path "$Runtime\node" | Out-Null
                Invoke-Checked $tar @('-xf',$archive,'-C',"$Runtime\node",'--strip-components','1')
            }
            'ffmpeg.zip' {
                Invoke-Checked $tar @('-xf',$archive,'-C',"$Runtime\bin",'--strip-components','2','*/bin/ffmpeg.exe','*/bin/ffprobe.exe')
            }
            default { Copy-Item -LiteralPath $archive -Destination "$Runtime\voice" }
        }
    }
    Copy-Item -LiteralPath "$Config\package.json","$Config\package-lock.json","$Config\requirements.lock","$Config\assets.json" -Destination $Runtime
    $python = "$Runtime\python\python.exe"
    $node = "$Runtime\node\node.exe"
    $priorPath = $env:PATH
    $priorTimeout = $env:PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT
    $priorBrowser = $env:PLAYWRIGHT_BROWSERS_PATH
    Push-Location -LiteralPath $Runtime
    try {
        $env:PATH = "$Runtime\bin;$Runtime\node;$priorPath"
        if (-not $priorTimeout) { $env:PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT = "180000" }
        $env:PLAYWRIGHT_BROWSERS_PATH = "$Runtime\browsers"
        Write-Host "Installing locked Python wheels"
        $argsPip = @('-I','-m','pip','--isolated','--disable-pip-version-check','install',
            '--only-binary=:all:','--require-hashes','--no-warn-script-location','-r',"$Runtime\requirements.lock")
        if ($env:PIP_CACHE_DIR) { $argsPip += @('--cache-dir',$env:PIP_CACHE_DIR) }
        Invoke-Checked $python $argsPip
        Invoke-Checked $python @('-I','-m','pip','--isolated','check')
        Write-Host "Installing Remotion and its React peers"
        Invoke-Checked $node @("$Runtime\node\node_modules\npm\bin\npm-cli.js",'ci','--ignore-scripts','--no-fund','--no-audit')
        $browserSource = if ($env:SCROLLCRAFT_BROWSER_CACHE) { $env:SCROLLCRAFT_BROWSER_CACHE } else { Join-Path (Split-Path $Runtime -Parent) "runtime\browsers" }
        Copy-ScrollCraftBrowsers $Runtime $browserSource
        Write-Host "Installing the Chromium headless shell and WebKit"
        Invoke-Checked $python @('-I','-m','playwright','install','--only-shell','chromium','webkit')
    } finally {
        Pop-Location
        $env:PATH = $priorPath
        $env:PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT = $priorTimeout
        $env:PLAYWRIGHT_BROWSERS_PATH = $priorBrowser
    }
}
