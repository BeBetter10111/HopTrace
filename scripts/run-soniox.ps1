[CmdletBinding()]
param(
    [string]$Audio = 'resOfTest/hoptrace-capture.wav',
    [string]$Output = (Join-Path $env:USERPROFILE 'Documents/HopTrace-Private/Session2/Soniox-original.json'),
    [switch]$Retry,
    [switch]$Split,
    [switch]$Diagnose
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$tool = Join-Path $root 'experiments/speech/session3.py'
$previousKey = $env:SONIOX_API_KEY
$secret = $null
Push-Location $root
try {
    $null = Get-Command python -CommandType Application
    if ($Diagnose) {
        if ($Retry -or $Split) { throw 'Use -Diagnose on its own.' }
        Write-Host 'Testing access with one second of synthetic silence. No recording or transcription job.'
    }
    else {
        if (-not (Test-Path -LiteralPath $Audio -PathType Leaf)) { throw "Audio file missing - $Audio" }
        if ((Test-Path -LiteralPath $Output) -and -not $Retry) {
            throw "Output already exists. Check the previous run before submitting again - $Output"
        }
        if ($Retry -and -not (Test-Path -LiteralPath $Output -PathType Leaf)) {
            throw 'No previous result found. Run without -Retry.'
        }
        if (-not (Test-Path -LiteralPath (Split-Path -Parent $Output) -PathType Container)) {
            throw 'The private output directory must exist.'
        }
        Write-Host "Audio: $Audio"
        if ($Split) { Write-Host 'Split mode uses up to 12 five-minute jobs and saves completed parts locally.' }
        if ($Retry) { Write-Host 'Retry resumes a known job. Without a job ID, it submits a new job and may incur charges.' }
        Write-Host 'Soniox will process the first 60 minutes of this recording.'
        Write-Host 'Confirm that all participants agreed to Soniox processing and the project has paid access.'
        if ((Read-Host 'Type SONIOX to continue or press Enter to cancel') -cne 'SONIOX') {
            Write-Host 'Cancelled before upload.'
            return
        }
    }
    if ([string]::IsNullOrWhiteSpace($previousKey)) {
        $secret = Read-Host 'Soniox project API key' -AsSecureString
        if ($secret.Length -eq 0) { throw 'No API key entered.' }
        $env:SONIOX_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    }
    if ($Diagnose) {
        & python -B $tool diagnose
        exit $LASTEXITCODE
    }
    $options = @('-B', $tool, 'transcribe', $Audio, $Output, '--confirm-soniox')
    if ($Retry) { $options += '--retry' }
    if ($Split) { $options += '--split' }
    & python @options
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "Saved: $Output"
}
finally {
    $env:SONIOX_API_KEY = $previousKey
    if ($null -ne $secret) { $secret.Dispose() }
    Pop-Location
}
