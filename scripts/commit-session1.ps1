<#
.SYNOPSIS
    Preview or create the HopTrace Session 1 commits.
.EXAMPLE
    .\scripts\commit-session1.ps1
.EXAMPLE
    .\scripts\commit-session1.ps1 -Apply
#>
[CmdletBinding()]
param([switch]$Apply)

$ErrorActionPreference = 'Stop'

$groups = @(
    @{
        Message = 'chore: ignore local recordings and private research files'
        Paths = @('.gitignore')
    }
    @{
        Message = 'docs: outline the 16 HopTrace sessions and decision gates'
        Paths = @('docs/sessions.md')
    }
    @{
        Message = 'docs: add Vietnamese interview questions and recruitment tracker'
        Paths = @('docs/interviews.vi.md')
    }
    @{
        Message = 'docs: prepare Vietnamese recording notice and consent checklist'
        Paths = @('docs/recording.vi.md')
    }
    @{
        Message = 'feat(capture): encode mono PCM samples as a 16 kHz WAV'
        Paths = @('experiments/capture/wav.js')
    }
    @{
        Message = 'feat(capture): buffer and flush PCM samples in an audio worklet'
        Paths = @('experiments/capture/pcm.js')
    }
    @{
        Message = 'feat(capture): add a looping 440 Hz test tab and shared styles'
        Paths = @(
            'experiments/capture/tone.html'
            'experiments/capture/tone.js'
            'experiments/capture/style.css'
        )
    }
    @{
        Message = 'feat(capture): record microphone and tab audio on localhost'
        Paths = @(
            'experiments/capture/server.mjs'
            'experiments/capture/index.html'
            'experiments/capture/capture.js'
        )
    }
    @{
        Message = 'docs: record browser capture results and Meet test procedure'
        Paths = @('docs/capture.md')
    }
    @{
        Message = 'docs: link Session 1 materials and local setup from the README'
        Paths = @('README.md')
    }
    @{
        Message = 'chore: automate the Session 1 commit sequence'
        Paths = @('scripts/commit-session1.ps1')
    }
)

function Invoke-Git {
    param([string[]]$Arguments)
    & git @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git failed ($LASTEXITCODE) - git $($Arguments -join ' ')"
    }
}

Push-Location (Join-Path $PSScriptRoot '..')
try {
    $branch = Invoke-Git @('branch', '--show-current')
    if (-not $branch) { throw 'Switch to a branch before creating commits.' }

    $staged = Invoke-Git @('diff', '--cached', '--name-only')
    if ($staged) { throw 'The index has staged changes. Commit or unstage them first.' }

    foreach ($state in @('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply')) {
        $statePath = Invoke-Git @('rev-parse', '--git-path', $state)
        if (Test-Path -LiteralPath $statePath) {
            throw "Finish the current Git operation first ($state)."
        }
    }

    $pending = @()
    foreach ($group in $groups) {
        foreach ($path in $group.Paths) {
            if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
                throw "Missing file - $path"
            }
        }
        $status = Invoke-Git (@('status', '--porcelain=v1', '--untracked-files=all', '--') + $group.Paths)
        if ($status) { $pending += $group }
    }

    Write-Host "Branch $branch | $($pending.Count) pending commits"
    foreach ($group in $pending) {
        Write-Host $group.Message
        foreach ($path in $group.Paths) { Write-Host "  $path" }
    }
    if (-not $pending.Count) { return }
    if (-not $Apply) {
        Write-Host 'Preview only. Run again with -Apply to create these commits.'
        return
    }

    foreach ($group in $pending) {
        Invoke-Git (@('add', '--') + $group.Paths)
        Invoke-Git @('diff', '--cached', '--check')
        Invoke-Git (@('commit', '-m', $group.Message, '--') + $group.Paths)
    }
    Write-Host "Created $($pending.Count) commits on $branch."
}
finally {
    Pop-Location
}
