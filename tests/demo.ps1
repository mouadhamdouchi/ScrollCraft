#requires -Version 5.1
[CmdletBinding()]
param([switch]$Preview, [string]$OutputDirectory)
. "$PSScriptRoot\..\scripts\common.ps1"
. "$project\scripts\dependencies.ps1"
$python = Join-Path $runtime 'python\python.exe'
$entry = Join-Path $skillRoot 'website-storytelling\scripts\story.py'
$site = Join-Path $project 'examples\sunfold'
if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path ([Environment]::GetFolderPath('MyVideos')) "Website Storytelling\Sunfold-$stamp"
}
$job = [IO.Path]::GetFullPath($OutputDirectory)
if ($job.StartsWith($project.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose an output folder outside the checkout.'
}
if (Test-Path -LiteralPath $job) { throw 'Use a fresh output folder for the demo.' }
$before = Get-TreeHash $site
$mode = if ($Preview) { 'preview' } else { 'build' }
Push-Location -LiteralPath $runtime
try {
    Invoke-Checked $python @('-B','-X','utf8','-u',$entry,'survey',$site,$job)
    Copy-Item -LiteralPath "$site\plan.json" -Destination $job
    Invoke-Checked $python @('-B','-X','utf8','-u',$entry,$mode,$job)
    $take = if ($Preview) { 'draft' } else { 'take' }
    $events = Get-Content -Raw -LiteralPath "$job\$take.json" -Encoding UTF8 | ConvertFrom-Json
    if ($events.errors.Count -or $events.events.Count -ne 10) { throw 'Inspect the browser report.' }
    $verified = @($events.events | Where-Object { $_.PSObject.Properties.Name -contains 'verified' })
    if ($verified.Count -ne 6) { throw 'Missing an expected interaction.' }
    if (-not $Preview) {
        $report = Get-Content -Raw -LiteralPath "$job\verification.json" -Encoding UTF8 | ConvertFrom-Json
        if (-not $report.decoded -or $report.warnings.Count -or $report.clicks -ne 7 -or
            $report.sha256 -ne (Get-FileHash -LiteralPath "$job\showcase.mp4").Hash) {
            throw 'Export verification failed.'
        }
    }
} finally {
    Pop-Location
    if ((Get-TreeHash $site) -ne $before) { throw 'The source project changed during the demo.' }
}
Write-Host "Demo passed. See $job"
