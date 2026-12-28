<#
.SYNOPSIS
    Preview or create the HopTrace Session 3 commits.
.EXAMPLE
    .\scripts\commit-session3.ps1
.EXAMPLE
    .\scripts\commit-session3.ps1 -Apply
#>
[CmdletBinding()]
param([switch]$Apply)

$ErrorActionPreference = 'Stop'
$utf8 = [System.Text.UTF8Encoding]::new($false, $true)

function Invoke-Git {
    param([string[]]$Arguments)
    & git @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git failed ($LASTEXITCODE) - git $($Arguments -join ' ')"
    }
}

function Get-Blob {
    param([string]$Path, [string]$Text, [switch]$Write)
    # Use Git's normal line-ending rules without rewriting the working file.
    $temp = [IO.Path]::GetTempFileName()
    try {
        [IO.File]::WriteAllText($temp, $Text, $utf8)
        $options = @('hash-object', "--path=$Path")
        if ($Write) { $options += '-w' }
        Invoke-Git ($options + @('--', $temp))
    }
    finally {
        Remove-Item -LiteralPath $temp
    }
}

function Read-Source {
    param([string]$Path)
    [IO.File]::ReadAllText((Resolve-Path -LiteralPath $Path).Path, $utf8).Replace("`r`n", "`n")
}

function Get-Section {
    param([string]$Text, [string]$Start, [string]$End)
    $first = $Text.IndexOf($Start, [StringComparison]::Ordinal)
    $last = $Text.IndexOf($End, [StringComparison]::Ordinal)
    if ($first -lt 0 -or $last -le $first) { throw "Unexpected section - $Start" }
    $Text.Substring($first, $last - $first)
}

function Get-Prefix {
    param([string]$Text, [string]$Heading)
    $index = $Text.IndexOf($Heading, [StringComparison]::Ordinal)
    if ($index -lt 1 -or $Text.LastIndexOf($Heading, [StringComparison]::Ordinal) -ne $index) {
        throw "Expected exactly one marker - $Heading"
    }
    $Text.Substring(0, $index).TrimEnd() + "`n"
}

Push-Location (Join-Path $PSScriptRoot '..')
try {
    $branch = Invoke-Git @('branch', '--show-current')
    if (-not $branch) { throw 'Switch to a branch before creating commits.' }
    if (Invoke-Git @('diff', '--cached', '--name-only')) {
        throw 'The index has staged changes. Commit or unstage them first.'
    }
    foreach ($state in @('MERGE_HEAD', 'CHERRY_PICK_HEAD', 'REVERT_HEAD', 'rebase-merge', 'rebase-apply')) {
        if (Test-Path -LiteralPath (Invoke-Git @('rev-parse', '--git-path', $state))) {
            throw "Finish the current Git operation first ($state)."
        }
    }

    $wer = 'experiments/speech/wer.py'
    $api = 'experiments/speech/soniox.py'
    $cli = 'experiments/speech/session3.py'
    $tests = 'experiments/speech/test_session3.py'
    $guide = 'docs/session3/soniox.vi.md'
    $w = Read-Source $wer
    $a = Read-Source $api
    $c = Read-Source $cli
    $t = Read-Source $tests
    $g = Read-Source $guide
    $sections = [regex]::Matches($g, '(?m)^## [^\n]+')
    if ($sections.Count -ne 6) { throw 'Unexpected Session 3 guide structure.' }

    # Each intermediate version is assembled from existing sections. Keep the
    # entry point and its registered commands together at every CLI step.
    $header = Get-Section $c 'def main():' '    local = commands.'
    $footer = $c.Substring($c.IndexOf('    args = parser.parse_args()'))
    $check = (Get-Prefix $c 'def reserve_result(') + "`n`n" + $header + $footer
    $local = (Get-Prefix $c 'def reserve_result(') + "`n`n" +
        (Get-Section $c 'def local_draft(' 'def transcribe_parts(') +
        $header + (Get-Section $c '    local = commands.' '    probe = commands.') + $footer
    $offline = (Get-Prefix $c 'def reserve_result(') + "`n`n" +
        (Get-Section $c 'def local_draft(' 'def transcribe_parts(') +
        (Get-Section $c 'def evaluate(' 'def main():') +
        $header + (Get-Section $c '    local = commands.' '    probe = commands.') +
        (Get-Section $c '    measure = commands.' '    args = parser.parse_args()') + $footer

    $testEnd = "`n`n" + $t.Substring($t.IndexOf('if __name__'))
    $evalTests = Get-Prefix $t 'class SonioxTest'
    $apiTests = (Get-Prefix $t '    def test_split_restart') + "`n`n" +
        (Get-Section $t '    def test_wav_cut' '    def test_interrupted_download') +
        (Get-Section $t '    def test_diagnostic_only' '    def test_success_and_failure')
    $retryTests = $apiTests + (Get-Section $t '    def test_retry_preserves' '    def test_wav_cut') +
        (Get-Section $t '    def test_interrupted_download' '    def test_diagnostic_only')

    $steps = @(
        @{ Path = $wer; Message = 'feat(speech): validate timed Vietnamese reference rows'; Text = Get-Prefix $w 'def words(' }
        @{ Path = $wer; Message = 'feat(speech): normalize Vietnamese words and measure edit distance'; Text = Get-Prefix $w 'def prepare_reference(' }
        @{ Path = $wer; Message = 'feat(speech): exclude unclear intervals from both transcripts'; Text = Get-Prefix $w 'def score(' }
        @{ Path = $wer; Message = 'feat(speech): report WER counts and the Gate 0 threshold' }
        @{ Path = $api; Message = 'feat(speech): extract the first hour of mono PCM'; Text = Get-Prefix $a 'def parts(' }
        @{ Path = $api; Message = 'feat(speech): split audio and align timestamps and speaker labels'; Text = Get-Prefix $a 'def upload_audio(' }
        @{ Path = $api; Message = 'feat(speech): compress uploads with lossless FLAC'; Text = Get-Prefix $a 'class ConnectionFailure' }
        @{ Path = $api; Message = 'feat(soniox): classify API errors and retry interrupted reads'; Text = Get-Prefix $a '    def transcribe(' }
        @{ Path = $api; Message = 'feat(soniox): poll jobs, resume downloads and clean up remote files' }
        @{ Path = $cli; Message = 'feat(session3): inspect local samples and review progress'; Text = $check }
        @{ Path = $cli; Message = 'feat(session3): convert offline Whisper drafts to timed JSON'; Text = $local }
        @{ Path = $cli; Message = 'feat(session3): score reviewed transcripts and preserve original names'; Text = $offline }
        @{ Path = $cli; Message = 'feat(session3): diagnose access and resume consented transcription' }
        @{ Path = $tests; Message = 'test(speech): prevent self-scoring of local drafts'; Text = (Get-Prefix $t '    def test_vietnamese_tones') + $testEnd }
        @{ Path = $tests; Message = 'test(speech): cover tone marks, edit distance and unclear speech'; Text = (Get-Prefix $t '    def test_draft_is_rejected') + $testEnd }
        @{ Path = $tests; Message = 'test(session3): preserve originals when correcting names'; Text = $evalTests + $testEnd }
        @{ Path = $tests; Message = 'test(soniox): check key handling, audio cutoff and synthetic diagnostics'; Text = $apiTests.TrimEnd() + $testEnd }
        @{ Path = $tests; Message = 'test(soniox): protect completed results and resume interrupted downloads'; Text = $retryTests.TrimEnd() + $testEnd }
        @{ Path = $tests; Message = 'test(session3): check split-job recovery and timestamp offsets'; Text = (Get-Prefix $t '    def test_success_and_failure') + $testEnd }
        @{ Path = $tests; Message = 'test(soniox): verify cleanup after successful and failed jobs' }
        @{ Path = 'scripts/run-soniox.ps1'; Message = 'feat(scripts): prompt securely for consent and Soniox credentials' }
        @{ Path = $guide; Message = 'docs: record Session 3 status and local checks'; Text = Get-Prefix $g $sections[1].Value }
        @{ Path = $guide; Message = 'docs: explain the no-cost Whisper workflow'; Text = Get-Prefix $g $sections[2].Value }
        @{ Path = $guide; Message = 'docs: describe consent and Soniox file processing'; Text = Get-Prefix $g $sections[3].Value }
        @{ Path = $guide; Message = 'docs: document diagnostics and resumable uploads'; Text = Get-Prefix $g $sections[4].Value }
        @{ Path = $guide; Message = 'docs: explain WER measurement and exclusions'; Text = Get-Prefix $g $sections[5].Value }
        @{ Path = $guide; Message = 'docs: describe speaker labels and name corrections' }
        @{ Path = 'README.md'; Message = 'docs: link the Session 3 speech evaluation guide' }
        @{ Path = 'scripts/commit-session3.ps1'; Message = 'chore: automate the Session 3 commit sequence' }
    )

    $pending = @()
    foreach ($path in ($steps.Path | Select-Object -Unique)) {
        $versions = @($steps | Where-Object Path -eq $path)
        $current = Invoke-Git @('ls-tree', 'HEAD', '--', $path)
        $headBlob = if ($current) { ($current -split '\s+')[2] } else { $null }
        $last = -1
        for ($i = 0; $i -lt $versions.Count; $i++) {
            $step = $versions[$i]
            if ($step.ContainsKey('Text')) {
                $step.Blob = Get-Blob -Path $path -Text $step.Text
            }
            else {
                if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing file - $path" }
                $step.Blob = Invoke-Git @('hash-object', "--path=$path", '--', $path)
            }
            if ($step.Blob -eq $headBlob) { $last = $i }
        }
        if ($last -lt 0 -and $headBlob -and ($path -ne 'README.md' -or $headBlob -ne '9ebf13f425c43a5573d5cb4480dcd30359b679eb')) {
            throw "Unexpected committed version - $path"
        }
        for ($i = $last + 1; $i -lt $versions.Count; $i++) { $pending += $versions[$i] }
    }

    Write-Host "Branch $branch | $($pending.Count) pending commits"
    foreach ($step in $pending) { Write-Host "$($step.Message) [$($step.Path)]" }
    if (-not $pending.Count) { return }
    if (-not $Apply) {
        Write-Host 'Preview only. Run again with -Apply to commit.'
        return
    }
    foreach ($step in $pending) {
        if ($step.ContainsKey('Text')) {
            $blob = Get-Blob -Path $step.Path -Text $step.Text -Write
        }
        else {
            $blob = Invoke-Git @('hash-object', '-w', "--path=$($step.Path)", '--', $step.Path)
        }
        if ($blob -ne $step.Blob) { throw "File changed during the run - $($step.Path)" }
        Invoke-Git @('update-index', '--add', '--cacheinfo', "100644,$blob,$($step.Path)")
        Invoke-Git @('diff', '--cached', '--check')
        $staged = Invoke-Git @('diff', '--cached', '--name-only')
        if (@($staged).Count -ne 1 -or $staged -ne $step.Path) { throw 'Unexpected staged files.' }
        if ((Invoke-Git @('rev-parse', ":$($step.Path)")) -ne $step.Blob) {
            throw "File changed during the run - $($step.Path)"
        }
        Invoke-Git @('commit', '-m', $step.Message)
    }
    Write-Host "Created $($pending.Count) commits on $branch."
}
finally {
    Pop-Location
}
