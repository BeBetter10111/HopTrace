<#
.SYNOPSIS
    Preview or create the HopTrace Session 4 commits.
.EXAMPLE
    .\scripts\commit-session4.ps1
.EXAMPLE
    .\scripts\commit-session4.ps1 -Apply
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

    $js = 'experiments/capture/capture.js'
    $html = 'experiments/capture/index.html'
    $css = 'experiments/capture/style.css'
    $api = 'experiments/meet/vexa.py'
    $cli = 'experiments/meet/session4.py'
    $tests = 'experiments/meet/test_session4.py'
    $meet = 'docs/session4/meet.vi.md'
    $zoom = 'docs/session4/zoom.vi.md'
    $source = Read-Source $js
    $markup = Read-Source $html
    $styles = Read-Source $css
    $v = Read-Source $api
    $c = Read-Source $cli
    $t = Read-Source $tests
    $m = Read-Source $meet
    $z = Read-Source $zoom
    $meetHeadings = [regex]::Matches($m, '(?m)^## [^\n]+')
    $zoomHeadings = [regex]::Matches($z, '(?m)^## [^\n]+')
    if ($meetHeadings.Count -ne 3 -or $zoomHeadings.Count -ne 3) {
        throw 'Unexpected Session 4 document structure.'
    }

    # Stage the meter UI and its behavior together before adding playback controls.
    $meters = $source.Replace((Get-Section $source 'playback.onloadedmetadata' 'function monitor('), '')
    $meters = $meters.Replace("const checkpoints = document.querySelector('#checkpoints')`n", '')
    $meters = $meters.Replace("  checkpoints.hidden = true`n", '')
    $meterHtml = $markup.Replace((Get-Section $markup '        <div class="controls" id="checkpoints"' '        <a id="download"'), '')
    $meterStyles = Get-Prefix $styles '#checkpoints {'

    # Preserve the CLI entry point and register only the commands available at each step.
    $check = (Get-Prefix $c 'def private_folder(').Replace((Get-Section $c 'from vexa import' 'def check_wav('), "`n`n")
    $main = Get-Section $c 'def main():' '    run = commands.'
    $parse = Get-Section $c '    args = parser.parse_args()' "    if args.action == 'download':"
    $footer = $c.Substring($c.IndexOf('if __name__'))
    $check += "`n`n" + $main + $parse + "`n`n" + $footer
    $download = (Get-Prefix $c '    run = commands.') + "`n" +
        (Get-Section $c '    retry = commands.' '    args = parser.parse_args()').Replace("run.get_default('output')", "Path.home() / 'Documents/HopTrace-Private/Session4'") +
        (Get-Section $c '    args = parser.parse_args()' '    code = meet_code(') + "`n`n" + $footer

    $steps = @(
        @{ Message = 'feat(capture): monitor microphone and shared-tab levels separately'; Files = @(
            @{ Path = $js; Text = $meters }
            @{ Path = $html; Text = $meterHtml }
            @{ Path = $css; Text = $meterStyles }
        ) }
        @{ Message = 'feat(capture): seek to the start, middle and end of a recording'; Files = @(
            @{ Path = $js }
            @{ Path = $html }
            @{ Path = $css }
        ) }
        @{ Message = 'feat(meet): validate Google Meet links and extract room codes'; Files = @(
            @{ Path = $api; Text = Get-Prefix $v 'class Vexa:' }
        ) }
        @{ Message = 'feat(vexa): add authenticated requests and bot join and leave controls'; Files = @(
            @{ Path = $api; Text = Get-Prefix $v '    def transcript(' }
        ) }
        @{ Message = 'feat(vexa): verify meeting identity before reading live segments'; Files = @(
            @{ Path = $api; Text = Get-Prefix $v '    def recording(' }
        ) }
        @{ Message = 'feat(vexa): validate recording ownership and media downloads'; Files = @(
            @{ Path = $api; Text = Get-Prefix $v 'def watch(' }
        ) }
        @{ Message = 'feat(vexa): count live segments and stop the bot after the check'; Files = @(
            @{ Path = $api; Text = Get-Prefix $v 'def download(' }
        ) }
        @{ Message = 'feat(vexa): wait for final audio and save it without overwriting files'; Files = @(@{ Path = $api }) }
        @{ Message = 'feat(meet): inspect local WAV duration and three audio checkpoints'; Files = @(
            @{ Path = $cli; Text = $check }
        ) }
        @{ Message = 'feat(meet): recover completed recordings using a private output folder'; Files = @(
            @{ Path = $cli; Text = $download }
        ) }
        @{ Message = 'feat(meet): confirm consent and collect live bot results'; Files = @(@{ Path = $cli }) }
        @{ Message = 'test(meet): reject links outside Google Meet'; Files = @(
            @{ Path = $tests; Text = Get-Prefix $t '    def test_live_segments' }
        ) }
        @{ Message = 'test(vexa): count draft and final segments once and download the correct audio'; Files = @(
            @{ Path = $tests; Text = Get-Prefix $t '    def test_wrong_recording_path' }
        ) }
        @{ Message = 'test(vexa): reject mismatched recording paths'; Files = @(
            @{ Path = $tests; Text = Get-Prefix $t '    def test_poll_failure' }
        ) }
        @{ Message = 'test(vexa): stop the bot after a polling error'; Files = @(@{ Path = $tests }) }
        @{ Message = 'docs: describe the three Google Meet capture checks'; Files = @(
            @{ Path = $meet; Text = Get-Prefix $m $meetHeadings[1].Value }
        ) }
        @{ Message = 'docs: explain live Vexa checks and recording retrieval'; Files = @(
            @{ Path = $meet; Text = Get-Prefix $m $meetHeadings[2].Value }
        ) }
        @{ Message = 'docs: record simulated capture results and pending calls'; Files = @(@{ Path = $meet }) }
        @{ Message = 'docs: document Zoom meeting authorization requirements'; Files = @(
            @{ Path = $zoom; Text = Get-Prefix $z $zoomHeadings[1].Value }
        ) }
        @{ Message = 'docs: compare Vexa web access with Zoom authorization requirements'; Files = @(
            @{ Path = $zoom; Text = Get-Prefix $z $zoomHeadings[2].Value }
        ) }
        @{ Message = 'docs: define conditions for reconsidering Zoom beta'; Files = @(@{ Path = $zoom }) }
        @{ Message = 'docs: reflect the Zoom decision in the delivery schedule'; Files = @(@{ Path = 'docs/sessions.md' }) }
        @{ Message = 'docs: link the Session 4 Meet and Zoom guides'; Files = @(@{ Path = 'README.md' }) }
        @{ Message = 'chore: automate the Session 4 commit sequence'; Files = @(@{ Path = 'scripts/commit-session4.ps1' }) }
    )

    $baseline = @{
        $js = '150d81ef13632fe6e1a09e348be1bd53e798bf21'
        $html = '6f6e73ad9f51b439c303d6b597b0e97382fb6dca'
        $css = '053a4ca6a44687498bf8975d137891244134b5b2'
        'README.md' = 'd2347828bf5452ef24e6fe1df90c2335fa264107'
        'docs/sessions.md' = '0f35635217a1b08012252fede376faba3c227f14'
    }
    # Validate all paths and snapshots before changing the index.
    $files = @($steps | ForEach-Object { $_.Files })
    foreach ($path in ($files.Path | Select-Object -Unique)) {
        $versions = @($files | Where-Object Path -eq $path)
        $current = Invoke-Git @('ls-tree', 'HEAD', '--', $path)
        $headBlob = if ($current) { ($current -split '\s+')[2] } else { $null }
        $last = -1
        for ($i = 0; $i -lt $versions.Count; $i++) {
            $file = $versions[$i]
            if ($file.ContainsKey('Text')) {
                $file.Blob = Get-Blob -Path $path -Text $file.Text
            }
            else {
                $file.Blob = Invoke-Git @('hash-object', "--path=$path", '--', $path)
            }
            if ($file.Blob -eq $headBlob) { $last = $i }
        }
        if ($last -lt 0 -and $headBlob -ne $baseline[$path]) {
            throw "Unexpected committed version - $path"
        }
        for ($i = 0; $i -lt $versions.Count; $i++) { $versions[$i].Done = $i -le $last }
    }

    $pending = @()
    foreach ($step in $steps) {
        $remaining = @($step.Files | Where-Object { -not $_.Done })
        if ($remaining.Count -eq 0) { continue }
        if ($remaining.Count -ne $step.Files.Count) { throw "Partially committed group - $($step.Message)" }
        $pending += $step
    }
    Write-Host "Branch $branch | $($pending.Count) pending commits"
    foreach ($step in $pending) {
        Write-Host "$($step.Message) [$($step.Files.Path -join ', ')]"
    }
    if (-not $pending.Count) { return }
    if (-not $Apply) {
        Write-Host 'Preview only. Run again with -Apply to commit.'
        return
    }

    foreach ($step in $pending) {
        foreach ($file in $step.Files) {
            if ($file.ContainsKey('Text')) {
                $blob = Get-Blob -Path $file.Path -Text $file.Text -Write
            }
            else {
                $blob = Invoke-Git @('hash-object', '-w', "--path=$($file.Path)", '--', $file.Path)
            }
            if ($blob -ne $file.Blob) { throw "File changed during the run - $($file.Path)" }
            Invoke-Git @('update-index', '--add', '--cacheinfo', "100644,$blob,$($file.Path)")
        }
        Invoke-Git @('diff', '--cached', '--check')
        $staged = @(Invoke-Git @('diff', '--cached', '--name-only'))
        if ($staged.Count -ne $step.Files.Count -or (Compare-Object $staged $step.Files.Path)) {
            throw 'Unexpected staged files.'
        }
        Invoke-Git @('commit', '-m', $step.Message)
    }
    Write-Host "Created $($pending.Count) commits on $branch."
}
finally {
    Pop-Location
}
