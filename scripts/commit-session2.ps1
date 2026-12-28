<#
.SYNOPSIS
    Preview or create the HopTrace Session 2 commits.
.EXAMPLE
    .\scripts\commit-session2.ps1
.EXAMPLE
    .\scripts\commit-session2.ps1 -Apply
.EXAMPLE
    .\scripts\commit-session2.ps1 -Apply -IncludeSession1Removal
#>
[CmdletBinding()]
param(
    [switch]$Apply,
    [switch]$IncludeSession1Removal
)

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

    $report = 'docs/session2/findings.vi.md'
    $readme = 'README.md'
    $oldScript = 'scripts/commit-session1.ps1'
    $findings = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $report).Path, $utf8)
    $intro = [IO.File]::ReadAllText((Resolve-Path -LiteralPath $readme).Path, $utf8)
    $headings = [regex]::Matches($findings, '(?m)^## [^\r\n]+')
    if ($headings.Count -ne 3 -or $intro.IndexOf('## Session 1') -lt 0) {
        throw 'Unexpected Session 2 document structure.'
    }
    $templates = (Get-Prefix $intro 'The [interview findings]') + "`n" + $intro.Substring($intro.IndexOf('## Session 1'))
    $steps = @(
        @{ Path = '.gitignore'; Message = 'chore: keep local interview notes and recordings out of Git' }
        @{ Path = 'docs/session2/interviews.vi.md'; Message = 'docs: add the interview worksheet and Gate 0 scoring rules' }
        @{ Path = 'docs/session2/reference.vi.md'; Message = 'docs: prepare the timed reference transcript and review checklist' }
        @{
            Path = $report
            Message = 'docs: summarize demand across 30 interviews by participant group'
            Text = Get-Prefix $findings $headings[1].Value
        }
        @{
            Path = $report
            Message = 'docs: record the evidence behind each interview classification'
            Text = Get-Prefix $findings $headings[2].Value
        }
        @{ Path = $report; Message = 'docs: identify decision changes and missing context in meeting records' }
        @{ Path = $readme; Message = 'docs: link the Session 2 worksheets and private storage instructions'; Text = $templates }
        @{ Path = $readme; Message = 'docs: publish the demand result and remaining validation steps' }
        @{ Path = 'scripts/commit-session2.ps1'; Message = 'chore: automate the Session 2 commit sequence' }
    )
    if ($IncludeSession1Removal) {
        if (Test-Path -LiteralPath $oldScript) { throw "Expected a deleted file - $oldScript" }
        $steps += @{ Path = $oldScript; Message = 'chore: remove the completed Session 1 commit script'; Delete = $true }
    }

    $pending = @()
    foreach ($path in ($steps.Path | Select-Object -Unique)) {
        $versions = @($steps | Where-Object Path -eq $path)
        $current = Invoke-Git @('ls-tree', 'HEAD', '--', $path)
        $headBlob = if ($current) { ($current -split '\s+')[2] } else { $null }
        $last = -1
        for ($i = 0; $i -lt $versions.Count; $i++) {
            $step = $versions[$i]
            if ($step.Delete) {
                $step.Blob = $null
            }
            elseif ($step.ContainsKey('Text')) {
                $step.Blob = Get-Blob -Path $path -Text $step.Text
            }
            else {
                if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing file - $path" }
                $step.Blob = Invoke-Git @('hash-object', "--path=$path", '--', $path)
            }
            if ($step.Blob -eq $headBlob) { $last = $i }
        }
        if ($last -lt 0 -and $headBlob -and $path -notin @('.gitignore', $readme, $oldScript)) {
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
            Invoke-Git @('update-index', '--add', '--cacheinfo', "100644,$blob,$($step.Path)")
        }
        else {
            Invoke-Git @('add', '--', $step.Path)
        }
        Invoke-Git @('diff', '--cached', '--check')
        $staged = Invoke-Git @('diff', '--cached', '--name-only')
        if (@($staged).Count -ne 1 -or $staged -ne $step.Path) { throw 'Unexpected staged files.' }
        if (-not $step.Delete -and (Invoke-Git @('rev-parse', ":$($step.Path)")) -ne $step.Blob) {
            throw "File changed during the run - $($step.Path)"
        }
        Invoke-Git @('commit', '-m', $step.Message)
    }
    Write-Host "Created $($pending.Count) commits on $branch."
}
finally {
    Pop-Location
}
