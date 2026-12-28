<#
.SYNOPSIS
    Preview or create the HopTrace Session 5 commits.
.EXAMPLE
    .\scripts\commit-session5.ps1
.EXAMPLE
    .\scripts\commit-session5.ps1 -Apply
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

    $models = 'experiments/embeddings/models.py'
    $encoder = 'experiments/embeddings/encoder.py'
    $index = 'experiments/embeddings/index.py'
    $traffic = 'experiments/embeddings/traffic.py'
    $cli = 'experiments/embeddings/session5.py'
    $tests = 'experiments/embeddings/test_session5.py'
    $guide = 'docs/session5/benchmark.vi.md'
    $m = Read-Source $models
    $e = Read-Source $encoder
    $i = Read-Source $index
    $c = Read-Source $cli
    $t = Read-Source $tests
    $g = Read-Source $guide
    $sections = [regex]::Matches($g, '(?m)^## [^\n]+')
    if ($sections.Count -ne 4) { throw 'Unexpected Session 5 report structure.' }

    # Keep each intermediate index worker executable and close the client on exit.
    $workerEnd = $i.Substring($i.IndexOf('            else:' + "`n" + "                raise ValueError('Unknown index operation.')"))
    $reset = (Get-Prefix $i "            elif action == 'store':") + "`n" + $workerEnd
    $store = (Get-Prefix $i "            elif action == 'query':") + "`n" + $workerEnd
    $localEncoder = Get-Prefix $e 'class Encoder:'
    $inference = Get-Prefix $e '    def query('
    $prepareOnly = (Get-Prefix $c 'DEFAULT_DRAFT =') + "`n`n" +
        (Get-Section $c 'def main():' '    benchmark = commands.') +
        (Get-Section $c '    args = parser.parse_args()' '    results = measure(') +
        "`n`n" + $c.Substring($c.IndexOf('if __name__'))
    $offlineTests = (Get-Prefix $t '    def test_loopback_traffic').Replace("from traffic import Traffic`n", '')
    $chunkTests = Get-Prefix $offlineTests '    def test_sparse_weights'
    $scope = (Get-Prefix $g $sections[0].Value) + "`n" + (Get-Section $g $sections[1].Value $sections[2].Value)
    $method = $scope + $g.Substring($g.IndexOf($sections[2].Value))

    $steps = @(
        @{ Message = 'feat(embeddings): pin model revisions and SHA-256 checksums'; Files = @(
            @{ Path = $models; Text = Get-Prefix $m 'def prepare(' }
        ) }
        @{ Message = 'feat(embeddings): cache and verify public models before inference'; Files = @(@{ Path = $models }) }
        @{ Message = 'feat(embeddings): add the model preparation command'; Files = @(
            @{ Path = $cli; Text = $prepareOnly }
        ) }
        @{ Message = 'feat(embeddings): validate the one-hour Whisper draft and segment times'; Files = @(
            @{ Path = $encoder; Text = Get-Prefix $e 'def chunks(' }
        ) }
        @{ Message = 'feat(embeddings): group adjacent segments with overlap and rebalance the tail'; Files = @(
            @{ Path = $encoder; Text = Get-Prefix $e 'def sparse_weights(' }
        ) }
        @{ Message = 'feat(embeddings): retain positive lexical weights per token'; Files = @(
            @{ Path = $encoder; Text = $localEncoder }
        ) }
        @{ Message = 'feat(embeddings): encode BGE-M3 and E5 vectors with ONNX Runtime'; Files = @(
            @{ Path = $encoder; Text = $inference }
        ) }
        @{ Message = 'feat(embeddings): apply the E5 query prefix during retrieval'; Files = @(@{ Path = $encoder }) }
        @{ Message = 'feat(index): initialize an in-memory Qdrant collection and track peak memory'; Files = @(
            @{ Path = $index; Text = $reset }
        ) }
        @{ Message = 'feat(index): store vectors with workspace and segment identifiers'; Files = @(
            @{ Path = $index; Text = $store }
        ) }
        @{ Message = 'feat(index): scope dense and hybrid retrieval and fuse results with RRF'; Files = @(@{ Path = $index }) }
        @{ Message = 'feat(benchmark): simulate ten meetings and verify WebSocket deliveries'; Files = @(@{ Path = $traffic }) }
        @{ Message = 'feat(benchmark): connect the local Qdrant worker over a private pipe'; Files = @(
            @{ Path = $cli; Text = (Get-Prefix $c 'def measure(') + "`n`n" + $prepareOnly.Substring($prepareOnly.IndexOf('def main():')) }
        ) }
        @{ Message = 'feat(benchmark): time indexing and concurrent queries against Gate 0 limits'; Files = @(@{ Path = $cli }) }
        @{ Message = 'test(embeddings): verify short-tail balancing and overlap'; Files = @(
            @{ Path = $tests; Text = $chunkTests }
        ) }
        @{ Message = 'test(embeddings): verify lexical weight selection'; Files = @(
            @{ Path = $tests; Text = $offlineTests }
        ) }
        @{ Message = 'test(benchmark): account for every PCM frame and viewer message'; Files = @(@{ Path = $tests }) }
        @{ Message = 'docs: record the benchmark sample and Windows resource constraints'; Files = @(
            @{ Path = $guide; Text = $scope.TrimEnd() + "`n" }
        ) }
        @{ Message = 'docs: explain traffic generation and CPU benchmark methodology'; Files = @(
            @{ Path = $guide; Text = Get-Prefix $method $sections[3].Value }
        ) }
        @{ Message = 'docs: provide reproducible Session 5 commands'; Files = @(@{ Path = $guide; Text = $method }) }
        @{ Message = 'docs: report BGE-M3 and E5 results and remaining Gate 0 checks'; Files = @(@{ Path = $guide }) }
        @{ Message = 'docs: link the Session 5 CPU benchmark'; Files = @(@{ Path = 'README.md' }) }
        @{ Message = 'chore: automate the Session 5 commit sequence'; Files = @(@{ Path = 'scripts/commit-session5.ps1' }) }
    )
    $baseline = @{ 'README.md' = 'edcac4d82c26397b3cc74e4fb18072e6f695e34c' }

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
