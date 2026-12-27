# Drives the middle stages of the comment-review chain over a fixture tree,
# for a smoke check that the chain from gather through proof still
# composes: a binder, a topology written into the run's jacket, the copies
# `stage open` seeds, the planted marks, the fold's proof, two turns in which
# every role answers what the fold carried forward, and the chief's
# dispositions closing what the turns still carry forward. Each stage closes
# on its closed proof, and the next stage's tree is that proof set over the
# one before it. The diff stage compares the tree stage 5 opens on with the
# text smoke_fixture.py says the plant makes land, and passes only when the
# two are identical. A second and a compacting editorial stage run over the
# trees the jacket builds for them, `proof --jacket` sets the whole run, and
# the partial stage sets the author's approval of two of the first stage's
# places and diffs the one page that leaves.
# Provisional -- it drives a prototype surface and may be thrown away once
# that surface settles.

param(
    [string]$Stop,
    [string]$Run
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

# One row per command name, so a rename touches this table alone. Flags for
# each call are written at the call site below.
$Cmd = @{
    gather = 'gather'; topology = 'topology'; mark = 'mark'; check = 'check'
    collate = 'collate'; turn = 'turn'; disposition = 'disposition'
    proof = 'proof'; addresses = 'addresses'; stage = 'stage'
    diff_mark = 'diff_mark'; human = 'human'
    prove_unchanged = 'prove_unchanged'; lost = 'lost'; freeform = 'freeform'
}

# The launcher every comment-review command runs through, written once so
# a change to how it is invoked is one edit.
$Launcher = @('uv', 'run', 'python', 'src/comment-review.py')

$RepoRoot = Split-Path -Parent $PSScriptRoot

# Captured before the script ever changes directory, so a relative -Run
# resolves against where the caller stood, not against $RepoRoot below.
$CallerLocation = Get-Location

if (-not $Run) {
    $RandomPart = [System.Guid]::NewGuid().ToString('N').Substring(0, 8)
    $Run = Join-Path ([System.IO.Path]::GetTempPath()) ("smoke-middle-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '-' + $RandomPart)
} else {
    # PowerShell expands a leading ~ only in a path it resolves itself, and
    # GetFullPath would read it as a directory named ~.
    if ($Run -match '^~(?=$|[\\/])') {
        $Run = $HOME + $Run.Substring(1)
    }
    # GetFullPath throws on a base that is not a fully qualified path, and a
    # registry or other non-filesystem location has none, so a relative -Run
    # from one is refused and an absolute one is resolved without a base.
    if ([System.IO.Path]::IsPathFullyQualified($Run)) {
        $Run = [System.IO.Path]::GetFullPath($Run)
    } elseif ($CallerLocation.Provider.Name -eq 'FileSystem') {
        $Run = [System.IO.Path]::GetFullPath($Run, $CallerLocation.ProviderPath)
    } else {
        Write-Host "-Run is relative and the current location is not a directory: $Run"
        exit 1
    }
}

# A run leaves no permanent code changes inside the repo, and its outputs
# belong outside it, so a -Run landing there is refused before any work is
# done.
$RepoRootTrimmed = $RepoRoot.TrimEnd([System.IO.Path]::DirectorySeparatorChar)
$RunTrimmed = $Run.TrimEnd([System.IO.Path]::DirectorySeparatorChar)
if ($RunTrimmed -eq $RepoRootTrimmed -or
    $Run.StartsWith($RepoRootTrimmed + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
    Write-Host "-Run resolves inside the repo: $Run"
    exit 1
}

# Formats a command line for a faithful paste into PowerShell: any
# argument -- the executable included -- holding anything besides a
# letter, digit or one of _ . / \ : = , - is single-quoted, with an
# embedded single quote doubled; everything else is left bare. The line
# is prefixed with "& " so a quoted executable (a path with a space)
# still runs -- a quoted path followed by arguments is a parse error
# without the call operator.
function Format-CommandLine {
    param([Parameter(Mandatory)] [string[]]$CommandLine)
    $formatted = $CommandLine | ForEach-Object {
        if ($_ -match '^[A-Za-z0-9_./\\:=,-]*$') {
            $_
        } else {
            "'" + ($_ -replace "'", "''") + "'"
        }
    }
    '& ' + ($formatted -join ' ')
}

# Runs one native command and checks its exit code against what the stage
# expects (0 unless -Expect says otherwise). The command's output goes to
# the host (Out-Host), so an in-process caller capturing this script's
# output gets only what the script Write-Outputs; under pwsh -File the
# host writes to stdout, so a caller capturing that process gets both.
# With -Capture it returns the command's standard output instead, for the
# calls whose output the script reads, and -AndErrors merges the command's
# standard error into what comes back -- a command that prints its refusals
# there, as `stage` does, says nothing on stdout to assert against.
#
# A wrong exit code stops the script: it prints any captured output, runs
# -OnFailure if given, then prints the stage name, the expected and actual
# exit codes, the directory it ran from and a command line that runs when
# pasted into PowerShell, and exits with the actual code, or 1 where that
# is 0. A missing executable stops it too, printing the stage name, the
# executable, the directory and the command line, and exiting 1.
# $PSNativeCommandUseErrorActionPreference is off above, so nothing but
# this function reports a native failure.
function Invoke-Checked {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string[]]$CommandLine,
        [int]$Expect = 0,
        [switch]$Capture,
        [switch]$AndErrors,
        [scriptblock]$OnFailure
    )
    $exe = $CommandLine[0]
    $rest = @($CommandLine | Select-Object -Skip 1)
    $captured = @()
    try {
        if ($Capture -and $AndErrors) {
            $captured = @(& $exe @rest 2>&1 | ForEach-Object { $_.ToString() })
        } elseif ($Capture) {
            $captured = @(& $exe @rest)
        } else {
            & $exe @rest | Out-Host
        }
    } catch [System.Management.Automation.CommandNotFoundException] {
        Write-Host "stage failed: $Stage"
        Write-Host "executable not found: $exe"
        Write-Host "directory: $((Get-Location).Path)"
        Write-Host "command: $(Format-CommandLine $CommandLine)"
        exit 1
    }
    # Held before -OnFailure runs, since a native command it runs sets
    # $LASTEXITCODE again.
    $actual = $LASTEXITCODE
    if ($actual -ne $Expect) {
        $captured | Out-Host
        if ($OnFailure) {
            & $OnFailure
        }
        Write-Host "stage failed: $Stage"
        Write-Host "expected exit code: $Expect"
        Write-Host "actual exit code: $actual"
        Write-Host "directory: $((Get-Location).Path)"
        Write-Host "command: $(Format-CommandLine $CommandLine)"
        if ($actual -ne 0) {
            exit $actual
        }
        exit 1
    }
    if ($Capture) {
        return $captured
    }
}

$OriginalDir = Join-Path $Run 'original'
$FixtureFile = Join-Path $OriginalDir 'fib.py'
$RateFile = Join-Path $OriginalDir 'rate.py'
$StoreFile = Join-Path $OriginalDir 'store.py'
$TallyFile = Join-Path $OriginalDir 'tally.py'
$BinderFile = Join-Path $Run 'binder.json'
# $Run is the jacket's run directory: `stage open` writes each stage's binder,
# root and copies beside the jacket, and records them in it.
$JacketFile = Join-Path $Run 'jacket.json'
$CopiesDir = Join-Path $Run 'copies'

# The four roles stage 4 dispatches to. The open stage fills $CopyFile with
# the copy `stage open` wrote for each, and $ReceivedFile with its received
# binder, which is the binder `check` reads the copy against.
$Roles = @('ownership-context', 'block-context', 'function-context', 'module-context')
$CopyFile = @{}
$ReceivedFile = @{}

$Proof0File = Join-Path $Run 'proof0.json'
$Batch1File = Join-Path $Run 'batch1.json'
$Proof1File = Join-Path $Run 'proof1.json'
$Batch2File = Join-Path $Run 'batch2.json'
# The second turn's own outputs. `proof2.json` belongs to the second editorial
# stage further down, so the proof this turn writes is named for the turn.
$TurnTwoProofFile = Join-Path $Run 'proof-turn2.json'
$Batch3File = Join-Path $Run 'batch3.json'
# The chief's first ruling leaves the ends of the move it agreed carried, and
# the final ruling emits the stage's closed copy-chief edit copy.
$PlacedFile = Join-Path $Run 'placed.json'
$FinalFile = Join-Path $Run 'final.json'
$Stage4ChiefFile = Join-Path $Run 'chief-4.json'
# What `proof --jacket` sets for the whole run, and the pages it must hold:
# the first stage's expected pages with the second stage's fib.py and the
# compacting stage's store.py written over them.
$ProofDir = Join-Path $Run 'proof'
$ProofExpectedDir = Join-Path $Run 'proof-expected'
$ExpectedDir = Join-Path $Run 'expected'
# The partial approval (Process #192): the revise `proof --only` pulls for the
# approved places, the page that revise must hold, and the path a refused
# single-end approval must not write (Process #195 item 5).
$PartialDir = Join-Path $Run 'partial'
$PartialExpectedDir = Join-Path $Run 'partial-expected'
$OneEndDir = Join-Path $Run 'one-end'
# The author's answers to the roles' human questions (Process #197, #198):
# the TOML answers file `human` writes and `collate`, `turn` and `check` read.
$HumanFile = Join-Path $Run 'human.toml'
$RoleDraftDir = Join-Path $Run 'role-draft'
$RoleExpectedDir = Join-Path $Run 'role-expected'
$CollideCopyFile = Join-Path $Run 'collide-copy.json'
$ParityCopyFile = Join-Path $Run 'parity-copy.json'
$WrapCopyFile = Join-Path $Run 'wrap-copy.json'
$WrapDraftDir = Join-Path $Run 'wrap-draft'
$WrapExpectedDir = Join-Path $Run 'wrap-expected'
$CollideDraftDir = Join-Path $Run 'collide-draft'
$CollideExpectedDir = Join-Path $Run 'collide-expected'
$SameSentenceCopyFile = Join-Path $Run 'same-sentence-copy.json'
$SameSentenceDraftDir = Join-Path $Run 'same-sentence-draft'
$SameSentenceExpectedDir = Join-Path $Run 'same-sentence-expected'

# The root refusal sub-plant (Process #178): a second checkout holding the same
# fixture, a binder and jacket over it, and where ownership-context's own copy
# is kept while that one stands in its place. The two paths below them are what
# a refused collate must not write.
$OtherDir = Join-Path $Run 'other'
$OtherBinderFile = Join-Path $Run 'other-binder.json'
$OtherRun = Join-Path $Run 'other-run'
$OtherJacketFile = Join-Path $OtherRun 'jacket.json'
$KeptCopyFile = Join-Path $Run 'kept-copy.json'
$OtherProofFile = Join-Path $Run 'other-proof.json'
$OtherBatchFile = Join-Path $Run 'other-batch.json'

# The ungathered-destination sub-plant (Process #187): a checkout holding the
# four fixture files and a fifth the binder never gathered, a run of its own
# whose one stage dispatches block-context alone, and its outputs through
# `mark`, `collate`, `disposition`, `stage close`, and `proof --jacket`.
$UngatheredDir = Join-Path $Run 'ungathered'
$UngatheredBinderFile = Join-Path $Run 'ungathered-binder.json'
$UngatheredRun = Join-Path $Run 'ungathered-run'
$UngatheredJacketFile = Join-Path $UngatheredRun 'jacket.json'
$UngatheredProofFile = Join-Path $UngatheredRun 'ungathered-proof.json'
$UngatheredClosedProofFile = Join-Path $UngatheredRun 'ungathered-proof-closed.json'
$UngatheredChiefFile = Join-Path $UngatheredRun 'ungathered-chief.json'
$UngatheredBatchFile = Join-Path $UngatheredRun 'ungathered-batch.json'
$UngatheredOutDir = Join-Path $Run 'ungathered-out'

# The cite refusal sub-plant (Process #181), and what a refused turn must not
# write.
$BadCiteDiffMarkFile = Join-Path $Run 'answers-block-context-bad-diff-mark.json'
$BadCiteAnswersFile = Join-Path $Run 'answers-block-context-bad-cite.json'
$BadCiteProofFile = Join-Path $Run 'bad-cite-proof.json'
$BadCiteBatchFile = Join-Path $Run 'bad-cite-batch.json'

# The second stage, whose topology row reads the revise the first stage's
# closed proof makes. `stage open` builds that tree and gathers its binder, so
# the addresses it rules on are the revise's own; the second stage's closed
# proof is what the expected page is compared with, in the tree the next
# stage opens on.
$SecondStage = '5'
$SecondRole = 'ownership-context'
$SecondProofFile = Join-Path $Run 'proof2.json'
$SecondChiefFile = Join-Path $Run 'chief-5.json'
# What collate writes for it before the chief rules, and the batch it must not
# write, since no role is owed a turn.
$SecondCollatedFile = Join-Path $Run 'proof2-collated.json'
$SecondBatchFile = Join-Path $Run 'batch-second.json'
$SecondExpectedDir = Join-Path $Run 'second-expected'

# The compacting stage (Process #193): its proof, its chief copy, and the page
# that proof must make. The refusal sub-plant needs no path of its own --
# `mark` writes nothing on a ruling it refuses.
$CompactingStage = '6'
$CompactingProofFile = Join-Path $Run 'proof3.json'
$CompactingChiefFile = Join-Path $Run 'chief-6.json'
$CompactingCollatedFile = Join-Path $Run 'proof3-collated.json'
$CompactingExpectedDir = Join-Path $Run 'compacted-expected'
# The widened-copy sub-plant (Process #193): a copy that added `correct` to
# what it says it admits, where the stage's own copy is kept while it stands
# in its place, and the proof path a refused collate must not write.
$WidenedCopyFile = Join-Path $Run 'copy3-widened.json'
$KeptCompactingCopyFile = Join-Path $Run 'copy3-kept.json'
$WidenedProofFile = Join-Path $Run 'proof3-widened.json'

# The `4a -> 4c(/2) -> 6` set-proof section (Process #441 Gate 5).
$SetProofRepo = Join-Path $Run 'set-proof-repo'
$SetProofBinder = Join-Path $Run 'set-proof-binder.json'
$SetProofRun = Join-Path $Run 'set-proof-run'
$SetProofJacket = Join-Path $SetProofRun 'jacket.json'
$SetProofHuman = Join-Path $SetProofRun 'human.toml'
$SetProof4a = Join-Path $SetProofRun 'proof4a.json'
$SetProof4aFinal = Join-Path $SetProofRun 'proof4a-final.json'
$SetProof4aChief = Join-Path $SetProofRun 'chief-4a.json'
$SetProof4c = Join-Path $SetProofRun 'proof4c.json'
$SetProof4cBatch = Join-Path $SetProofRun 'batch4c.json'
$SetProof4cTurn1 = Join-Path $SetProofRun 'proof4c-turn1.json'
$SetProof4cBatch2 = Join-Path $SetProofRun 'batch4c-turn2.json'
$SetProof4cFinal = Join-Path $SetProofRun 'proof4c-final.json'
$SetProof4cChief = Join-Path $SetProofRun 'chief-4c.json'
$SetProof6 = Join-Path $SetProofRun 'proof6.json'
$SetProof6Chief = Join-Path $SetProofRun 'chief-6.json'
$SetProofOut = Join-Path $Run 'set-proof-out'

# Multi-role [[code_concern]] survival section.
$MultiConcernRepo = Join-Path $Run 'multi-concern-repo'
$MultiConcernBinder = Join-Path $Run 'multi-concern-binder.json'
$MultiConcernRun = Join-Path $Run 'multi-concern-run'
$MultiConcernJacket = Join-Path $MultiConcernRun 'jacket.json'
$MultiConcernHuman = Join-Path $MultiConcernRun 'human.toml'

# CLI-only freeform + stage reopen + cleanup + freeform prove_unchanged section.
$FreeformRepo = Join-Path $Run 'freeform-repo'
$FreeformBinder = Join-Path $Run 'freeform-binder.json'
$FreeformRun = Join-Path $Run 'freeform-run'
$FreeformJacket = Join-Path $FreeformRun 'jacket.json'
$FreeformChief4 = Join-Path $FreeformRun 'chief-4.json'
$FreeformDraftOnlyDir = Join-Path $Run 'freeform-draft-only'

# Cross-stage 4a -> 4c vacated address, partial move, advisory note, and --only dependency section.
$CrossRepo = Join-Path $Run 'cross-stage-repo'
$CrossBinder = Join-Path $Run 'cross-stage-binder.json'
$CrossRun = Join-Path $Run 'cross-stage-run'
$CrossJacket = Join-Path $CrossRun 'jacket.json'
$CrossOut = Join-Path $Run 'cross-stage-out'
$CrossSelectiveOut = Join-Path $Run 'cross-stage-selective-out'

# The one-liner that writes the four fixture files into a directory, used by
# the fixture stage and by the second tree the root refusal sub-plant gathers.
$WriteFixtures = 'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_fixture, write_rate_fixture, write_store_fixture, write_tally_fixture; root = Path(sys.argv[1]); write_fixture(root); write_rate_fixture(root); write_store_fixture(root); write_tally_fixture(root)'

# Commits a directory's files as a checkout of its own, since a jacket
# records the run's pre-edit commit. core.autocrlf is off so every tree built
# from that commit holds the LF bytes the fixture wrote.
function Initialize-Checkout {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string]$Dir
    )
    Invoke-Checked -Stage "$Stage init" -CommandLine @('git', '-C', $Dir, 'init', '-q')
    Invoke-Checked -Stage "$Stage config" -CommandLine @('git', '-C', $Dir, 'config', 'core.autocrlf', 'false')
    Invoke-Checked -Stage "$Stage add" -CommandLine @('git', '-C', $Dir, 'add', '.')
    Invoke-Checked -Stage "$Stage commit" -CommandLine @(
        'git', '-C', $Dir, '-c', 'user.name=smoke', '-c', 'user.email=smoke@example.invalid',
        'commit', '-q', '-m', 'fixture'
    )
}

# One opened stage as -Jacket records it, each path resolved against the
# jacket's own directory: Root, Binder, and Copies, the copies it dispatched
# in dispatch order, with Received, each copy's received binder, beside them.
function Get-StageEntry {
    param(
        [Parameter(Mandatory)] [string]$Name,
        [string]$Jacket = $JacketFile
    )
    $base = Split-Path -Parent $Jacket
    $entry = (Get-Content -LiteralPath $Jacket -Raw | ConvertFrom-Json).stages.$Name
    $copies = @($entry.dispatched | ForEach-Object { [System.IO.Path]::GetFullPath($_, $base) })
    [pscustomobject]@{
        Root = [System.IO.Path]::GetFullPath($entry.root, $base)
        Binder = [System.IO.Path]::GetFullPath($entry.binder, $base)
        Copies = $copies
        Received = @($copies | ForEach-Object { Join-Path (Join-Path (Split-Path -Parent $_) 'binders') (Split-Path -Leaf $_) })
    }
}

# Stops the script unless every line in -Expected is one of the lines a
# command printed, whole. A command's report names each human question on a
# line of its own, so a line matched whole is the question and its answer as
# the command put them, not a fragment that could sit inside another line.
function Assert-Lines {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [AllowEmptyCollection()] [string[]]$Printed,
        [Parameter(Mandatory)] [string[]]$Expected,
        [Parameter(Mandatory)] [string[]]$CommandLine
    )
    $missing = @($Expected | Where-Object { @($Printed) -notcontains $_ })
    if ($missing.Count -gt 0) {
        Write-Host "stage failed: $Stage"
        Write-Host 'expected the lines:'
        $missing | ForEach-Object { Write-Host "  $_" }
        Write-Host 'the command printed:'
        $Printed | Out-Host
        Write-Host "command: $(Format-CommandLine $CommandLine)"
        exit 1
    }
}

# Stops the script if a command that rolled back wrote any of -Paths.
function Assert-NotWritten {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string[]]$Paths
    )
    foreach ($written in $Paths) {
        if (Test-Path -LiteralPath $written) {
            Write-Host "stage failed: $Stage"
            Write-Host "a rolled-back command wrote $written"
            exit 1
        }
    }
}

# Splits line-oriented argv records emitted by `smoke_fixture.emit_*`, where
# each token occupies one line and a blank line separates records.
function Split-Records {
    param([Parameter(Mandatory)] [AllowEmptyCollection()] [AllowEmptyString()] [string[]]$Lines)
    $records = @()
    $current = @()
    foreach ($line in $Lines) {
        if ($line -eq '') {
            if ($current.Count -gt 0) {
                $records += ,$current
                $current = @()
            }
        } else {
            $current += $line
        }
    }
    if ($current.Count -gt 0) {
        $records += ,$current
    }
    return ,$records
}

# Captures SHA-256 digests of every file directly inside -Dir (excluding .git).
function Get-FileHashes {
    param([Parameter(Mandatory)] [string]$Dir)
    $hashes = @{}
    foreach ($file in (Get-ChildItem -LiteralPath $Dir -File)) {
        $hashes[$file.Name] = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
    }
    return $hashes
}

# Stops the script if any file directly inside -Dir changed from -Expected.
function Assert-SameHashes {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string]$Dir,
        [Parameter(Mandatory)] [hashtable]$Expected
    )
    $now = Get-FileHashes -Dir $Dir
    if ($now.Count -ne $Expected.Count) {
        Write-Host "stage failed: $Stage"
        Write-Host "file count changed in ${Dir}: expected $($Expected.Count), got $($now.Count)"
        exit 1
    }
    foreach ($name in $Expected.Keys) {
        if (-not $now.ContainsKey($name) -or $now[$name] -cne $Expected[$name]) {
            Write-Host "stage failed: $Stage"
            Write-Host "checkout file changed: $name"
            exit 1
        }
    }
}

# Stops the script unless -Path exists.
function Assert-Exists {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string]$Path
    )
    if (-not (Test-Path -LiteralPath $Path)) {
        Write-Host "stage failed: $Stage"
        Write-Host "expected path to exist: $Path"
        exit 1
    }
}

# Stops the script unless -Text contains every substring in -Needles.
function Assert-ContainsAll {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string]$Text,
        [Parameter(Mandatory)] [string[]]$Needles,
        [string]$Context = ''
    )
    foreach ($needle in $Needles) {
        if (-not $Text.Contains($needle)) {
            Write-Host "stage failed: $Stage"
            $where = if ($Context) { " in $Context" } else { '' }
            Write-Host "expected marker '$needle'$where"
            exit 1
        }
    }
}

# Runs one native command with stdout and stderr captured separately, verifying
# its exit code against -Expect.
function Invoke-SplitStreams {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [string[]]$CommandLine,
        [int]$Expect = 0
    )
    $psi = [System.Diagnostics.ProcessStartInfo]::new()
    $psi.FileName = $CommandLine[0]
    for ($i = 1; $i -lt $CommandLine.Count; $i++) {
        $psi.ArgumentList.Add($CommandLine[$i])
    }
    $psi.WorkingDirectory = (Get-Location).Path
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.UseShellExecute = $false
    $proc = [System.Diagnostics.Process]::Start($psi)
    $stderrTask = $proc.StandardError.ReadToEndAsync()
    $stdout = $proc.StandardOutput.ReadToEnd()
    $stderr = $stderrTask.GetAwaiter().GetResult()
    $proc.WaitForExit()
    if ($proc.ExitCode -ne $Expect) {
        Write-Host "stage failed: $Stage"
        Write-Host "expected exit code: $Expect"
        Write-Host "actual exit code: $($proc.ExitCode)"
        Write-Host "stdout: $stdout"
        Write-Host "stderr: $stderr"
        Write-Host "command: $(Format-CommandLine $CommandLine)"
        exit 1
    }
    [pscustomobject]@{ Stdout = $stdout; Stderr = $stderr }
}

# The lines a command prints for the human questions in `HUMAN[Stage]`:
# `asks the human <at>: <role> -- <question>; <tail>` before the answer is
# recorded, `answered by the human <at>: <role> -- <answer>; <tail>` once it
# is. The tail is the command's own, so each caller names it, writing {role}
# where the command names the role that asked.
function Get-HumanLines {
    param(
        [Parameter(Mandatory)] [string]$Stage,
        [Parameter(Mandatory)] [ValidateSet('asks', 'answered')] [string]$As,
        [Parameter(Mandatory)] [string]$Tail
    )
    $rows = Invoke-Checked -Stage "human rows $Stage" -Capture -CommandLine @(
        'uv', 'run', 'python', '-c',
        'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import emit_human_rows; emit_human_rows(sys.argv[1])',
        $Stage
    )
    foreach ($line in $rows) {
        $parts = $line -split "`t", 4
        $role, $at, $question, $answer = $parts[0], $parts[1], $parts[2], $parts[3]
        $end = $Tail.Replace('{role}', $role)
        if ($As -eq 'asks') {
            "asks the human ${at}: $role -- $question; $end"
        } else {
            "answered by the human ${at}: $role -- $answer; $end"
        }
    }
}

# Each entry is one stage's work, and the chain as this script leaves it ends
# at partial. Each block runs in its own scope, so a variable a stage assigns
# is gone when the next stage starts: what a later stage reads is a path
# above, the jacket, or a table above that a stage fills in place, as open
# fills $CopyFile. Add an entry to $Stages to extend the chain, and a path
# variable above for anything the new stage writes.
$Stages = [ordered]@{
    fixture = {
        New-Item -ItemType Directory -Path $OriginalDir | Out-Null
        Invoke-Checked -Stage 'fixture' -CommandLine @(
            'uv', 'run', 'python', '-c',
            $WriteFixtures,
            $OriginalDir
        )
        Initialize-Checkout -Stage 'fixture' -Dir $OriginalDir
    }
    gather = {
        Invoke-Checked -Stage 'gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $OriginalDir, '--out', $BinderFile,
            $FixtureFile, $RateFile, $StoreFile, $TallyFile
        ))
    }
    topology = {
        # Three stages, written into the run's jacket with the pre-edit commit
        # and the scope: the four roles at once, then one role reading the
        # revise the first stage's closed proof makes, then the compacting
        # stage. A jacket's stages are one chain, so `compose` writes each
        # later stage's `reads` as the revise of the stage before it, which is
        # what decides the tree `stage open` builds for it. `--build` verifies
        # the rows it writes.
        Invoke-Checked -Stage 'plant-compacting' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_compacting; write_compacting(Path(sys.argv[1]))',
            $Run
        )
        $compacting = @(Invoke-Checked -Stage 'compacting row' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import emit_compacting_topology_args; emit_compacting_topology_args()'
        ))
        Invoke-Checked -Stage 'topology-build' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $BinderFile, '--run', $Run,
            '--ref', 'HEAD', '--repo', $OriginalDir,
            'fib.py', 'rate.py', 'store.py', 'tally.py',
            '--stage', ('4=' + ($Roles -join ',')),
            '--stage', ($SecondStage + '=' + $SecondRole)
        ) + $compacting)
    }
    open = {
        Invoke-Checked -Stage 'stage open 4' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $JacketFile, '--stage', '4', '--repo', $OriginalDir
        ))
        # Each copy names its own role, so the copies are found by what they
        # hold rather than by the file names `stage open` gives them. The plant
        # marks one copy per role, so a role with none, or with more than one
        # -- a role stage 4 sharded -- stops the run here.
        $entry = Get-StageEntry -Name '4'
        $written = @(for ($i = 0; $i -lt $entry.Copies.Count; $i++) {
            [pscustomobject]@{
                Role = (Get-Content -LiteralPath $entry.Copies[$i] -Raw | ConvertFrom-Json).role
                Path = $entry.Copies[$i]
                Received = $entry.Received[$i]
            }
        })
        foreach ($role in $Roles) {
            $held = @($written | Where-Object Role -EQ $role)
            if ($held.Count -ne 1) {
                Write-Host 'stage failed: stage open 4'
                Write-Host "copies for ${role}: $($held.Count), where the plant marks one"
                Write-Host "jacket: $JacketFile"
                exit 1
            }
            $CopyFile[$role] = $held[0].Path
            $ReceivedFile[$role] = $held[0].Received
        }
        # Save an unruled seeded copy for the wrap draft check before `mark`
        # modifies ownership-context's copy.
        Copy-Item -LiteralPath $CopyFile['ownership-context'] -Destination $WrapCopyFile
    }
    # One `mark` call per ruling per role: `mark` takes one ruling per call
    # and has no bulk pass. `LANDINGS` in smoke_fixture.py names what each
    # planted place makes land. An empty place is in no copy, since a copy
    # is seeded with the places that hold prose, so an add there creates its
    # slot in its own role's copy and no other role has one to rule on:
    # fib.py's a2, b8, b17 and c3 and the addresses row's place take one call
    # each. A row's comment names a fib.py place by its cue alone; the three
    # rate.py rows, last, name their page.
    mark = {
        Invoke-Checked -Stage 'plant-texts' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_texts; write_texts(Path(sys.argv[1]))',
            $Run
        )
        # The places `summary` adds, which every role cleans below.
        $Untouched = @(Invoke-Checked -Stage 'untouched places' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import UNTOUCHED; print("\n".join(UNTOUCHED))'
        ))
        # One file per text a `mark` call below plants from
        # `smoke_fixture.LANDINGS` -- written above by `write_texts`, named
        # here to match its own naming rather than read back from it. A
        # correction names two files, its false clause and its true clause,
        # and so does the patch, its from clause and its to clause. Every
        # name carries the page as well as the cue, which is what
        # `smoke_fixture.file_for` spells. The addresses row's file is not
        # here: it is named at that row from the address `addresses find` returns.
        $LandingFile = @{
            fib_c6_false = Join-Path $Run 'fib-c6-false.txt'
            fib_c6_true = Join-Path $Run 'fib-c6-true.txt'
            fib_c1_false = Join-Path $Run 'fib-c1-false.txt'
            fib_c1_true = Join-Path $Run 'fib-c1-true.txt'
            rate_c3_from = Join-Path $Run 'rate-c3-from.txt'
            rate_c3_to = Join-Path $Run 'rate-c3-to.txt'
            fib_b0 = Join-Path $Run 'fib-b0.txt'
            fib_a2 = Join-Path $Run 'fib-a2.txt'
            fib_b8 = Join-Path $Run 'fib-b8.txt'
            fib_b17 = Join-Path $Run 'fib-b17.txt'
            fib_c3 = Join-Path $Run 'fib-c3.txt'
            fib_c12 = Join-Path $Run 'fib-c12.txt'
            fib_a0 = Join-Path $Run 'fib-a0.txt'
            store_b1 = Join-Path $Run 'store-b1.txt'
            store_b3 = Join-Path $Run 'store-b3.txt'
            store_b8 = Join-Path $Run 'store-b8.txt'
            store_b9 = Join-Path $Run 'store-b9.txt'
            store_b10 = Join-Path $Run 'store-b10.txt'
            store_b11 = Join-Path $Run 'store-b11.txt'
            store_b12 = Join-Path $Run 'store-b12.txt'
            store_b7_false = Join-Path $Run 'store-b7-false.txt'
            store_b7_true = Join-Path $Run 'store-b7-true.txt'
            store_c5_false = Join-Path $Run 'store-c5-false.txt'
            store_c5_true = Join-Path $Run 'store-c5-true.txt'
            tally_b1 = Join-Path $Run 'tally-b1.txt'
            tally_b3 = Join-Path $Run 'tally-b3.txt'
        }
        # a0 -- the module docstring, already filled. block-context adds over
        # it: `--change` is the text it adds and `--raw-text` the docstring as
        # it will read, which keeps every word already there in order, so
        # `mark` accepts the add (Process #132 and #176); the other three
        # clean it.
        Invoke-Checked -Stage 'mark a0 block-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@a0',
            '--instruction', 'add',
            '--missing', 'nothing states why the recursion is counted',
            '--anchor', '`__doc__`',
            '--change', '"""and why it is counted"""',
            '--raw-text', "@$($LandingFile.fib_a0)",
            '--reason', 'the module docstring says what it counts but not what for',
            '--cite', 'fib.py:1', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark a0 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@a0',
                '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
            ))
        }
        # c12 -- beside `if n < 2:`, already filled with `# base case`.
        # ownership-context adds over it with a `--raw-text` that drops `base`
        # and `case`, and `mark` refuses it: an add at a place holding prose
        # reads with every word of that prose, in order (Process #132 and
        # #176). The refusal is asserted by its exit code and by the line
        # naming the place and the word dropped. The copy is left as it was, so
        # ownership-context then cleans c12 as the other three do.
        $c12Add = $Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'fib.py@c12',
            '--instruction', 'add',
            '--missing', 'nothing notes which values are already fibonacci numbers',
            '--anchor', '`n < 2`',
            '--change', '# 0 and 1 are already fibonacci numbers',
            '--raw-text', "@$($LandingFile.fib_c12)",
            '--reason', 'the base case deserves saying why it needs no recursion',
            '--cite', 'fib.py:27', '--repo', $OriginalDir
        )
        $refused = Invoke-Checked -Stage 'mark c12 ownership-context add refused' -Expect 1 -Capture -CommandLine $c12Add
        if (-not (($refused -join "`n").Contains("fib.py@c12: the text does not keep 'base'"))) {
            Write-Host 'stage failed: mark c12 ownership-context add refused'
            Write-Host 'expected a refusal naming fib.py@c12 and the word it drops; mark printed:'
            $refused | Out-Host
            Write-Host "directory: $((Get-Location).Path)"
            Write-Host "command: $(Format-CommandLine $c12Add)"
            exit 1
        }
        foreach ($role in $Roles) {
            Invoke-Checked -Stage "mark c12 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@c12',
                '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
            ))
        }
        # b8 -- the empty gap above `return wrapper`, absent b.
        Invoke-Checked -Stage 'mark b8 block-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@b8',
            '--instruction', 'add',
            '--missing', 'nothing notes that counting is finished before wrapper returns',
            '--anchor', '`return wrapper`',
            '--change', "@$($LandingFile.fib_b8)",
            '--reason', 'the return is the last step and nothing says so',
            '--cite', 'fib.py:18', '--repo', $OriginalDir
        ))
        # b17 -- the empty closing gap after the dunder-main block, absent b.
        Invoke-Checked -Stage 'mark b17 module-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'fib.py@b17',
            '--instruction', 'add',
            '--missing', 'nothing notes that the module has nothing left to do here',
            '--anchor', '`__main__`',
            '--change', "@$($LandingFile.fib_b17)",
            '--reason', 'the module ends here and nothing says so',
            '--cite', 'fib.py:34', '--repo', $OriginalDir
        ))
        # c3 -- the empty room beside `@functools.wraps(fn)`, absent c.
        Invoke-Checked -Stage 'mark c3 function-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'fib.py@c3',
            '--instruction', 'add',
            '--missing', "nothing notes that wraps preserves fn's identity",
            '--anchor', '`functools.wraps`',
            '--change', "@$($LandingFile.fib_c3)",
            '--reason', 'the decorator is why wrapper still looks like fn',
            '--cite', 'fib.py:12', '--repo', $OriginalDir
        ))
        # a1 -- the code concern (Process #199), read from `CODE_CONCERN`: a
        # human-review query whose `settles` reads `code concern`.
        # block-context raises it; the other three have nothing to add.
        # `check` names it, and the collate stage has the author answer it
        # `add a TODO` and block-context replace it with a correct and the TODO
        # before the fold.
        $concernLines = @(Invoke-Checked -Stage 'code concern fields' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import CODE_CONCERN as c; print("\n".join([c["address"], c["shape"], c["attempted"], c["settles"], c["reason"], c["cite"]]))'
        ))
        $cAddr, $cShape, $cAttempted, $cSettles, $cReason, $cCite = $concernLines
        Invoke-Checked -Stage "mark $cAddr block-context code concern" -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', $cAddr,
            '--instruction', 'query', '--shape', $cShape,
            '--attempted', $cAttempted,
            '--settles', $cSettles,
            '--reason', $cReason,
            '--cite', $cCite, '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark a1 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@a1',
                '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
            ))
        }
        # c6 -- the lone mark. block-context settles it alone; the other three
        # defer with a scope-declaring query rather than clean, per Process #89.
        # The true clause is spelled `--true=@path`, which argparse reads as it
        # reads `--true @path`: mark reads the file either way, and the literal
        # path never lands in the claim (mark-defects T23, smoke T5).
        Invoke-Checked -Stage 'mark c6 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@c6',
            '--instruction', 'correct',
            '--false', "@$($LandingFile.fib_c6_false)", "--true=@$($LandingFile.fib_c6_true)",
            '--reason', 'counting is the whole job of the decorator, worded oddly',
            '--cite', 'fib.py:15', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark c6 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@c6',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'block-context',
                '--reason', "this paragraph's subject is the decorator's own accounting, not my remit",
                '--cite', 'fib.py:15', '--repo', $OriginalDir
            ))
        }
        # c1 -- two differ. block-context and function-context correct the same
        # clause to different text, both reading that clause from one file;
        # ownership-context and module-context clean.
        Invoke-Checked -Stage 'mark c1 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@c1',
            '--instruction', 'correct',
            '--false', "@$($LandingFile.fib_c1_false)", '--true', "@$($LandingFile.fib_c1_true)",
            '--reason', 'the fixture calls this a cache everywhere else',
            '--cite', 'fib.py:6', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark c1 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'fib.py@c1',
            '--instruction', 'correct',
            '--false', "@$($LandingFile.fib_c1_false)", '--true', 'computed or not',
            '--reason', 'the counter increments whether or not the value was computed',
            '--cite', 'fib.py:6', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'module-context')) {
            Invoke-Checked -Stage "mark c1 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@c1',
                '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
            ))
        }
        # a3 -- three differ. block-, function- and module-context each correct
        # the same clause a third way; ownership-context clean.
        Invoke-Checked -Stage 'mark a3 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@a3',
            '--instruction', 'correct',
            '--false', 'counting from fib(0) = 0', '--true', 'counting up from fib(0) = 0',
            '--reason', "counting up matches the recursion's own direction",
            '--cite', 'fib.py:26', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark a3 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'fib.py@a3',
            '--instruction', 'correct',
            '--false', 'counting from fib(0) = 0', '--true', 'starting at fib(0) = 0',
            '--reason', 'the signature takes n, not a running count',
            '--cite', 'fib.py:26', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark a3 module-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'fib.py@a3',
            '--instruction', 'correct',
            '--false', 'counting from fib(0) = 0', '--true', 'beginning at fib(0) = 0',
            '--reason', "matches the module docstring's own wording",
            '--cite', 'fib.py:26', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark a3 ownership-context clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'fib.py@a3',
            '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
        ))
        # b9 -- the recast. block-context and module-context each correct the
        # same clause a different way; ownership-context and function-context
        # clean.
        # smoke T7: block-context places a first ruling at b9, takes it back
        # with --withdraw, and places the one that lands below -- the copy
        # holds only the second (mark-defects T24).
        Invoke-Checked -Stage 'mark b9 block-context first correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@b9',
            '--instruction', 'correct',
            '--false', 'logged sees', '--true', 'logged looks at',
            '--reason', 'a first reading, taken back below',
            '--cite', 'fib.py:21', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark b9 block-context withdraw' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@b9',
            '--withdraw', '--instruction', 'correct'
        ))
        Invoke-Checked -Stage 'mark b9 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'fib.py@b9',
            '--instruction', 'correct',
            '--false', 'logged sees', '--true', 'logged watches',
            '--reason', "watches matches the decorator's own verb elsewhere",
            '--cite', 'fib.py:21', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark b9 module-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'fib.py@b9',
            '--instruction', 'correct',
            '--false', 'logged sees', '--true', 'logged tracks',
            '--reason', "tracks matches the module's own CALLS counter",
            '--cite', 'fib.py:21', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context')) {
            Invoke-Checked -Stage "mark b9 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@b9',
                '--instruction', 'clean', '--cite', 'fib.py:1', '--repo', $OriginalDir
            ))
        }
        # b14 -- the drop. ownership-context drops the paragraph; the other
        # three defer with a scope-declaring query rather than clean.
        Invoke-Checked -Stage 'mark b14 ownership-context drop' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'fib.py@b14',
            '--instruction', 'drop',
            '--drop', '    # Two calls per level, which is what the counter measures.',
            '--reason', 'the line above already names the two recursive calls',
            '--cite', 'fib.py:29', '--repo', $OriginalDir
        ))
        foreach ($role in @('block-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark b14 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@b14',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'ownership-context',
                '--reason', "this paragraph's subject is placement within the body, not my remit",
                '--cite', 'fib.py:29', '--repo', $OriginalDir
            ))
        }
        # b1 -- the move, to b0. ownership-context moves it; the other three
        # defer with a scope-declaring query rather than clean. The whole
        # paragraph leaves, so the snippet `--change` subtracts from b1 and the
        # `--raw-text` b0 reads with are the same text (Process #172 and #175).
        Invoke-Checked -Stage 'mark b1 ownership-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'fib.py@b1',
            '--instruction', 'move', '--from', 'fib.py@b1', '--to', 'fib.py@b0',
            '--change', "@$($LandingFile.fib_b0)", '--raw-text', "@$($LandingFile.fib_b0)",
            '--reason', 'module state belongs above the import, not below it',
            '--cite', 'fib.py:5', '--repo', $OriginalDir
        ))
        foreach ($role in @('block-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark b1 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'fib.py@b1',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'ownership-context',
                '--reason', "this paragraph's subject is where module state is declared, not my remit",
                '--cite', 'fib.py:5', '--repo', $OriginalDir
            ))
        }
        # Two moves mark refuses and writes nothing for, so the copy the fold
        # reads is unchanged: one out of the code, which is not carried yet and
        # is routed to a human-review query (Process #173, smoke T4), and one
        # to a bare cue, which names a place on no page (smoke T5).
        $outOfCode = $Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'fib.py@b9',
            '--instruction', 'move', '--from', 'fib.py@b9', '--to', 'docs/history.md',
            '--change', '# The cache sits inside the decorator stack on purpose.',
            '--raw-text', '# The cache sits inside the decorator stack on purpose.',
            '--reason', 'why the stack is ordered is history, not a rule for this code',
            '--cite', 'fib.py:21', '--repo', $OriginalDir
        )
        $refused = Invoke-Checked -Stage 'mark b9 module-context move out of the code refused' -Expect 1 -Capture -CommandLine $outOfCode
        if (-not (($refused -join "`n").Contains('human-review-necessary'))) {
            Write-Host 'stage failed: mark b9 module-context move out of the code refused'
            Write-Host 'expected a refusal routing the role to a human-review query; mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $outOfCode)"
            exit 1
        }
        $bareCue = $Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'fib.py@b1',
            '--instruction', 'move', '--from', 'fib.py@b1', '--to', 'b0',
            '--change', '# Module state, written by the wrapper and read by the caller.',
            '--raw-text', '# Module state, written by the wrapper and read by the caller.',
            '--reason', 'module state belongs above the import',
            '--cite', 'fib.py:5', '--repo', $OriginalDir
        )
        $refused = Invoke-Checked -Stage 'mark b1 module-context move to a bare cue refused' -Expect 1 -Capture -CommandLine $bareCue
        if (-not (($refused -join "`n").Contains('`path@cue`'))) {
            Write-Host 'stage failed: mark b1 module-context move to a bare cue refused'
            Write-Host 'expected a refusal naming the path@cue form; mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $bareCue)"
            exit 1
        }
        # a2 -- the empty place for wrapper's docstring, absent a.
        Invoke-Checked -Stage 'mark a2 function-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'fib.py@a2',
            '--instruction', 'add',
            '--missing', 'wrapper has no docstring', '--anchor', '`wrapper`',
            '--change', "@$($LandingFile.fib_a2)",
            '--reason', 'wrapper is the declared function; logged only wraps it',
            '--cite', 'fib.py:13', '--repo', $OriginalDir
        ))
        # The addresses row -- one add whose address this script does not
        # spell. It asks `addresses find` for the `b` place at the line
        # `smoke_fixture.LANDINGS[ADDRESSER_ROW].line` gives, and stops unless
        # the address that comes back is `ADDRESSER_ROW`.
        $rowLines = @(Invoke-Checked -Stage 'addresser row' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import ADDRESSER_ROW, LANDINGS; print(ADDRESSER_ROW); print(LANDINGS[ADDRESSER_ROW].line)'
        ))
        $rowAddress, $rowLine = $rowLines[0], $rowLines[1]
        $addresserCommand = $Launcher + @(
            $Cmd.addresses, 'find', '--repo', $OriginalDir, '--file', 'fib.py',
            '--line', $rowLine, '--series', 'b'
        )
        $found = Invoke-Checked -Stage 'addresser' -Capture -CommandLine $addresserCommand
        $fields = @($found)[0] -split "`t"
        $addedAddress = $fields[0]
        if ($addedAddress -cne $rowAddress) {
            Write-Host 'stage failed: addresser'
            Write-Host "planted address: $rowAddress"
            Write-Host "addresser returned: $addedAddress"
            Write-Host "directory: $((Get-Location).Path)"
            Write-Host "command: $(Format-CommandLine $addresserCommand)"
            exit 1
        }
        # `write_texts` names an add's file after its address's page and cue,
        # which `smoke_fixture.file_for` spells and this composes to match.
        $addedParts = $addedAddress.Split('@')
        $addedFile = Join-Path $Run ([System.IO.Path]::GetFileNameWithoutExtension($addedParts[0]) + '-' + $addedParts[1] + '.txt')
        Invoke-Checked -Stage "mark $addedAddress module-context add" -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', $addedAddress,
            '--instruction', 'add',
            '--missing', 'nothing says what running the module directly does',
            '--anchor', '`__name__`',
            '--change', "@$addedFile",
            '--reason', 'the entry point is where a reader looks to see how it runs',
            '--cite', "fib.py:$rowLine", '--repo', $OriginalDir
        ))
        # rate.py@b1 -- the composition. block-context corrects the first
        # sentence on the paragraph's first line and function-context the
        # second on its last; the line between is untouched, so the two
        # edits meet on no line and collate composes them. ownership-context
        # and module-context clean.
        Invoke-Checked -Stage 'mark rate.py@b1 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'rate.py@b1',
            '--instruction', 'correct',
            '--false', 'Zero calls give', '--true', 'No calls give',
            '--reason', 'the guard tests for no calls at all, not for a count',
            '--cite', 'rate.py:5', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark rate.py@b1 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'rate.py@b1',
            '--instruction', 'correct',
            '--false', 'never above one', '--true', 'never more than one',
            '--reason', 'more than names the comparison the division is bounded by',
            '--cite', 'rate.py:7', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'module-context')) {
            Invoke-Checked -Stage "mark rate.py@b1 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'rate.py@b1',
                '--instruction', 'clean', '--cite', 'rate.py:1', '--repo', $OriginalDir
            ))
        }
        # rate.py@c3 -- the patch. module-context rewords the trailing
        # comment, citing the page as every patch does.
        # function-context cannot tell whether the wording wants changing and
        # defers with an unable-to-determine query; ownership-context and
        # block-context defer with a scope-declaring query. A query of either
        # shape abstains, so the fold settles the patch alone.
        Invoke-Checked -Stage 'mark rate.py@c3 module-context patch' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'rate.py@c3',
            '--instruction', 'patch',
            '--cite', 'rate.py:1',
            '--from', "@$($LandingFile.rate_c3_from)", '--to', "@$($LandingFile.rate_c3_to)",
            '--reason', 'fraction names the ratio the division returns',
            '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark rate.py@c3 function-context query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'rate.py@c3',
            '--instruction', 'query', '--shape', 'unable-to-determine',
            '--attempted', 'read the comment against the division on its line',
            '--settles', 'another role',
            '--reason', 'the code does not say which word for the ratio is wanted',
            '--cite', 'rate.py:7', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'block-context')) {
            Invoke-Checked -Stage "mark rate.py@c3 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'rate.py@c3',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'module-context',
                '--reason', "this paragraph's subject is the wording of one comment, not my remit",
                '--cite', 'rate.py:7', '--repo', $OriginalDir
            ))
        }
        # rate.py@b5 -- the drop of a place that owns a leading, the blank
        # line below it. block-context drops share's comment; the other three
        # defer with a scope-declaring query rather than clean.
        Invoke-Checked -Stage 'mark rate.py@b5 block-context drop' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'rate.py@b5',
            '--instruction', 'drop',
            '--drop', '    # Kept for callers that ask for a share rather than a rate.',
            '--reason', "share's one line already says it hands the call to rate",
            '--cite', 'rate.py:13', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark rate.py@b5 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'rate.py@b5',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'block-context',
                '--reason', "this paragraph's subject is what share's body already says, not my remit",
                '--cite', 'rate.py:13', '--repo', $OriginalDir
            ))
        }
        # store.py@b1 -- the partial move, to store.py@b3. ownership-context
        # takes the paragraph's second sentence: `--change` is that snippet,
        # subtracted from b1 exactly once, and `--raw-text` is b3's paragraph
        # as it will read with the snippet on a line of its own (Process #172
        # and #175). The origin keeps its first sentence where a whole-
        # paragraph move would have emptied it. The other three roles defer
        # with a scope-declaring query.
        Invoke-Checked -Stage 'mark store.py@b1 ownership-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'store.py@b1',
            '--instruction', 'move', '--from', 'store.py@b1', '--to', 'store.py@b3',
            '--change', "@$($LandingFile.store_b1)", '--raw-text', "@$($LandingFile.store_b3)",
            '--reason', 'what is never removed is a fact about a miss, not about a lookup',
            '--cite', 'store.py:2', '--repo', $OriginalDir
        ))
        foreach ($role in @('block-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark store.py@b1 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b1',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'ownership-context',
                '--reason', "this paragraph's subject is which function a sentence belongs to, not my remit",
                '--cite', 'store.py:2', '--repo', $OriginalDir
            ))
        }
        # store.py@b3 -- where that snippet arrives. ownership-context was
        # handed a slot here as well as at the origin, and reports nothing
        # about the paragraph itself; the move is what rules the place. The
        # other three defer.
        Invoke-Checked -Stage 'mark store.py@b3 ownership-context clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', 'store.py@b3',
            '--instruction', 'clean', '--cite', 'store.py:1', '--repo', $OriginalDir
        ))
        foreach ($role in @('block-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark store.py@b3 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b3',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'ownership-context',
                '--reason', "this paragraph's subject is which function a sentence belongs to, not my remit",
                '--cite', 'store.py:7', '--repo', $OriginalDir
            ))
        }
        # store.py@b5 -- the contested placement. module-context moves the
        # whole paragraph to store.py@b12, the gap between the last two
        # functions, so its `--change` and its `--raw-text` are one text;
        # block-context reads the same place and marks a human-review query.
        # The collate stage has the author answer it and block-context
        # replace it with a clean, which leaves it owed a say on the
        # placement; it stets the move in both turns, and the chief rules the
        # placement once, for the original, in DISPOSITIONS (Process #201).
        # The other two roles defer.
        Invoke-Checked -Stage 'mark store.py@b5 module-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'store.py@b5',
            '--instruction', 'move', '--from', 'store.py@b5', '--to', 'store.py@b12',
            '--change', "@$($LandingFile.store_b12)", '--raw-text', "@$($LandingFile.store_b12)",
            '--reason', 'rounding is the last thing the module does and reads as its closing note',
            '--cite', 'store.py:12', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark store.py@b5 block-context query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'store.py@b5',
            '--instruction', 'query', '--shape', 'human-review-necessary',
            '--attempted', 'read the comment against the rounding on the line below it',
            '--settles', 'human',
            '--reason', 'whether this note belongs beside the code or at the foot is the author''s call',
            '--cite', 'store.py:12', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context')) {
            Invoke-Checked -Stage "mark store.py@b5 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b5',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'block-context',
                '--reason', "this paragraph's subject is where a note sits on the page, not my remit",
                '--cite', 'store.py:12', '--repo', $OriginalDir
            ))
        }
        # store.py@b7 -- the lone proposal against cleans. module-context
        # corrects; the other three clean rather than defer, so the corrected
        # text is one none of them has seen and collate carries the place
        # forward to exactly those three as a composition (Process #180).
        # Their `clean` answers in the turn settle it.
        Invoke-Checked -Stage 'mark store.py@b7 module-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'store.py@b7',
            '--instruction', 'correct',
            '--false', "@$($LandingFile.store_b7_false)", '--true', "@$($LandingFile.store_b7_true)",
            '--reason', 'the guard tests the count, which is not the same as nothing having happened',
            '--cite', 'store.py:18', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'block-context', 'function-context')) {
            Invoke-Checked -Stage "mark store.py@b7 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b7',
                '--instruction', 'clean', '--cite', 'store.py:1', '--repo', $OriginalDir
            ))
        }
        # store.py@c5 -- the correct whose change is wider than its claim.
        # block-context writes the change itself rather than leaving `mark` to
        # derive it from the clauses, and it drops `wants`, a word the claim
        # never names. The fold reports that under its own heading for the
        # chief and rolls nothing back for it (Process #177), so the change
        # lands. The other three roles defer.
        Invoke-Checked -Stage 'mark store.py@c5 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'store.py@c5',
            '--instruction', 'correct',
            '--false', "@$($LandingFile.store_c5_false)", '--true', "@$($LandingFile.store_c5_true)",
            '--change', '  # two decimal places, as the report asks',
            '--reason', 'round(x, 2) keeps two decimal places, which two places alone does not say',
            '--cite', 'store.py:13', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "mark store.py@c5 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@c5',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the comment against the rounding on its line',
                '--settles', 'block-context',
                '--reason', 'what round(x, 2) keeps is the block below me, not my remit',
                '--cite', 'store.py:13', '--repo', $OriginalDir
            ))
        }
        # store.py@b9 -- the agreed move. block-context moves the whole
        # paragraph up to store.py@b8, the gap above the declaration it
        # describes; function-context rewords it where it stands, so it is
        # owed a say on the placement, and both ends are to come until the
        # placement is decided (Process #200, #201). It agrees in the first
        # turn, the move is agreed and stays filed at b9 and b8, and the second
        # turn asks each end: the three other roles clean the arrival at b8,
        # and the empty remainder at b9 against the rewording is an escalation
        # the chief rules in DISPOSITIONS (Process #205).
        Invoke-Checked -Stage 'mark store.py@b9 block-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'store.py@b9',
            '--instruction', 'move', '--from', 'store.py@b9', '--to', 'store.py@b8',
            '--change', "@$($LandingFile.store_b9)", '--raw-text', "@$($LandingFile.store_b8)",
            '--reason', 'the paragraph says what total is for, which is read above the declaration',
            '--cite', 'store.py:22', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark store.py@b9 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'store.py@b9',
            '--instruction', 'correct',
            '--false', 'number of lookups', '--true', 'count of lookups',
            '--reason', 'the body returns a count, and count is the word the module uses',
            '--cite', 'store.py:23', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'module-context')) {
            Invoke-Checked -Stage "mark store.py@b9 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b9',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the comment against the declaration it sits under',
                '--settles', 'block-context',
                '--reason', 'where this note belongs on the page is not my remit',
                '--cite', 'store.py:22', '--repo', $OriginalDir
            ))
        }
        # store.py@b11 -- the move its own filer withdraws. module-context
        # takes the paragraph's second sentence to store.py@b10, the gap above
        # the declaration; block-context rewords that same sentence where it
        # stands, so it is owed a say on the placement -- the two roles that
        # defer at the origin defer on the move -- and both ends are to come
        # while the placement is undecided. block-context stets it in the
        # first turn, so it is put again to both roles; in the second,
        # module-context withdraws it and the move is off at both of its ends
        # (Process #129, #195). The origin's rewording is then a text
        # module-context has not seen, carried past the last turn, and the
        # chief takes it in in DISPOSITIONS.
        Invoke-Checked -Stage 'mark store.py@b11 module-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'store.py@b11',
            '--instruction', 'move', '--from', 'store.py@b11', '--to', 'store.py@b10',
            '--change', "@$($LandingFile.store_b11)", '--raw-text', "@$($LandingFile.store_b10)",
            '--reason', 'the sentence is about the store as a whole, not about this lookup',
            '--cite', 'store.py:28', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark store.py@b11 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'store.py@b11',
            '--instruction', 'correct',
            '--false', 'Every lookup', '--true', 'Each lookup',
            '--reason', 'the function is handed one key, so one lookup is what it answers',
            '--cite', 'store.py:28', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'function-context')) {
            Invoke-Checked -Stage "mark store.py@b11 $role query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@b11',
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'block-context',
                '--reason', 'which of the two sentences belongs here is not my remit',
                '--cite', 'store.py:28', '--repo', $OriginalDir
            ))
        }
        # store.py@a7 -- two-role composition whose turn-1 answer exercises
        # `("composition", "withdraw")` when block-context drops its side.
        Invoke-Checked -Stage 'mark store.py@a7 block-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', 'store.py@a7',
            '--instruction', 'correct',
            '--false', 'Two numbers, one line.', '--true', 'Two values, one line.',
            '--reason', 'summary returns two computed values',
            '--cite', 'store.py:32', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark store.py@a7 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'store.py@a7',
            '--instruction', 'correct',
            '--false', 'count and the share', '--true', 'count and share',
            '--reason', 'both nouns share one article',
            '--cite', 'store.py:34', '--repo', $OriginalDir
        ))
        foreach ($role in @('ownership-context', 'module-context')) {
            Invoke-Checked -Stage "mark store.py@a7 $role clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', 'store.py@a7',
                '--instruction', 'clean', '--cite', 'store.py:1', '--repo', $OriginalDir
            ))
        }
        # `summary`'s remaining four places, which this stage leaves alone.
        foreach ($address in $Untouched) {
            foreach ($role in $Roles) {
                Invoke-Checked -Stage "mark $address $role clean" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $CopyFile[$role], '--address', $address,
                    '--instruction', 'clean', '--cite', "$(($address -split '@')[0]):1", '--repo', $OriginalDir
                ))
            }
        }
        # tally.py@b1 -- the chief's two-step ruling. module-context takes the
        # paragraph's second sentence to tally.py@b3, the comment in
        # `repeats`, as the partial move at store.py@b1 does, and cleans b3
        # beside its own move. function-context corrects b3 where it stands
        # and cleans b1, and block-context cleans both, so each is owed a say
        # on the placement; ownership-context defers at both. block-context
        # stets the move in both turns, so it is contested when the turns are
        # spent: the chief takes module-context's side, which agrees the move
        # and leaves both ends carried, and then rules each end.
        Invoke-Checked -Stage 'mark tally.py@b1 module-context move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'tally.py@b1',
            '--instruction', 'move', '--from', 'tally.py@b1', '--to', 'tally.py@b3',
            '--change', "@$($LandingFile.tally_b1)", '--raw-text', "@$($LandingFile.tally_b3)",
            '--reason', 'a repeat is what repeats counts, so the sentence defines it there',
            '--cite', 'tally.py:7', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark tally.py@b3 module-context clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['module-context'], '--address', 'tally.py@b3',
            '--instruction', 'clean', '--cite', 'tally.py:1', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark tally.py@b3 function-context correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'tally.py@b3',
            '--instruction', 'correct',
            '--false', 'asked again', '--true', 'asked for a key again',
            '--reason', 'a lookup that repeats asks for a key, not for anything at all',
            '--cite', 'tally.py:8', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'mark tally.py@b1 function-context clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $CopyFile['function-context'], '--address', 'tally.py@b1',
            '--instruction', 'clean', '--cite', 'tally.py:1', '--repo', $OriginalDir
        ))
        foreach ($address in @('tally.py@b1', 'tally.py@b3')) {
            Invoke-Checked -Stage "mark $address block-context clean" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile['block-context'], '--address', $address,
                '--instruction', 'clean', '--cite', "$(($address -split '@')[0]):1", '--repo', $OriginalDir
            ))
            Invoke-Checked -Stage "mark $address ownership-context query" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile['ownership-context'], '--address', $address,
                '--instruction', 'query', '--shape', 'outside-my-role',
                '--attempted', 'read the paragraph against the code at this place',
                '--settles', 'block-context',
                '--reason', 'which function a sentence about repeats belongs to is not my remit',
                '--cite', 'tally.py:2', '--repo', $OriginalDir
            ))
        }
    }
    # `check` over each of the four copies, before `collate`, whose exit code
    # cannot say the same: collate is expected to exit 4 below, and in its
    # exit codes an escalation outranks a place a role left unruled, so a
    # copy short of a ruling would still meet that expectation. `check`
    # exits 1 on it.
    #
    # block-context's copy holds the two human-review queries the mark stage
    # planted, at fib.py@a1 and store.py@b5, and nothing else the fold would
    # send back, so `check` names each question and exits 5 (ASKS_THE_HUMAN)
    # rather than 1: the role's part is done, and the task agent asks the
    # author before `collate` folds (Process #197). The other three exit 0.
    check = {
        foreach ($role in $Roles) {
            $checkCopy = $Launcher + @(
                $Cmd.check, '--edit-copy', $CopyFile[$role], '--binder', $ReceivedFile[$role]
            )
            if ($role -ne 'block-context') {
                Invoke-Checked -Stage "check $role" -CommandLine $checkCopy
                continue
            }
            $printed = Invoke-Checked -Stage "check $role asks the human" -Expect 5 -Capture -CommandLine $checkCopy
            Assert-Lines -Stage "check $role asks the human" -Printed $printed -CommandLine $checkCopy -Expected @(
                Get-HumanLines -Stage 'collate' -As 'asks' -Tail "this is the role's part done -- hand the copy back, and the task agent asks it"
            )
        }
        # no-command-for-the-middle T99: check resolves a move's destination
        # against the real page, as collate does. A copy of module-context's
        # copy moves fib.py@b14 to fib.py@b99, a place fib.py does not carry.
        # `mark` runs the same admission and refuses it as it places, so the
        # move is written into the copy by hand, as a role writes its copy
        # with its file-write tool, and check names it.
        Copy-Item -LiteralPath $CopyFile['module-context'] -Destination $ParityCopyFile
        $parityMark = $Launcher + @(
            $Cmd.mark, '--edit-copy', $ParityCopyFile, '--address', 'fib.py@b14',
            '--instruction', 'move', '--from', 'fib.py@b14', '--to', 'fib.py@b99',
            '--change', '    # Two calls per level, which is what the counter measures.',
            '--raw-text', '    # Two calls per level, which is what the counter measures.',
            '--reason', 'the counting note belongs with the counter',
            '--cite', 'fib.py:29', '--repo', $OriginalDir
        )
        $named = Invoke-Checked -Stage 'check parity mark refused' -Expect 1 -Capture -CommandLine $parityMark
        if (-not (($named -join "`n").Contains("carries no place 'b99'"))) {
            Write-Host 'stage failed: check parity mark refused'
            Write-Host 'expected mark to name fib.py@b99 as a place fib.py does not carry; mark printed:'
            $named | Out-Host
            Write-Host "command: $(Format-CommandLine $parityMark)"
            exit 1
        }
        Invoke-Checked -Stage 'check parity plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import tamper_parity_copy; tamper_parity_copy(Path(sys.argv[1]), Path(sys.argv[2]))',
            $ParityCopyFile, $OriginalDir
        )
        $parity = $Launcher + @($Cmd.check, '--edit-copy', $ParityCopyFile, '--binder', $ReceivedFile['module-context'])
        $named = Invoke-Checked -Stage 'check parity refused' -Expect 1 -Capture -CommandLine $parity
        if (-not (($named -join "`n").Contains("carries no place 'b99'"))) {
            Write-Host 'stage failed: check parity refused'
            Write-Host 'expected check to name fib.py@b99 as a place fib.py does not carry; check printed:'
            $named | Out-Host
            Write-Host "command: $(Format-CommandLine $parity)"
            exit 1
        }
    }
    # `proof --copy` over one role's own copy, before the fold -- the draft the
    # brief tells a role it may pull to read its marks as they would stand.
    # `write_role_draft` writes what smoke_fixture.py says that role's marks
    # make land, and git compares it with the draft: every place the role
    # marked clean or query keeps its prose (docket-defects T10).
    draft = {
        Invoke-Checked -Stage 'draft' -CommandLine ($Launcher + @(
            $Cmd.proof, '--copy', $CopyFile['function-context'], '--repo', $OriginalDir,
            '--out', $RoleDraftDir
        ))
        New-Item -ItemType Directory -Path $RoleExpectedDir | Out-Null
        Invoke-Checked -Stage 'draft-expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_role_draft; write_role_draft(Path(sys.argv[1]))',
            $RoleExpectedDir
        )
        Invoke-Checked -Stage 'draft-diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $RoleExpectedDir, $RoleDraftDir
        )
        # docket-defects T11, over a copy of that role's copy: a move from
        # rate.py@b5 into rate.py@b1, a place the role also corrected. It is a
        # copy so the fold still reads the role's own. Each refusal below
        # writes nothing, and the composing same-sentence move is placed on a
        # copy of its own -- so the collide copy the draft reads holds the one
        # move placed on it.
        Copy-Item -LiteralPath $CopyFile['function-context'] -Destination $CollideCopyFile
        Invoke-Checked -Stage 'collide plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_collide_plant; write_collide_plant(Path(sys.argv[1]))',
            $Run
        )
        $collideMove = $Launcher + @(
            $Cmd.mark, '--edit-copy', $CollideCopyFile, '--address', 'rate.py@b5',
            '--instruction', 'move', '--from', 'rate.py@b5', '--to', 'rate.py@b1',
            '--change', '    # Kept for callers that ask for a share rather than a rate.',
            '--reason', "share's comment says what rate's does, and belongs with it",
            '--cite', 'rate.py:11', '--repo', $OriginalDir
        )
        # The moved comment alone as the destination text discards the
        # paragraph b1 already holds: the move's row reads the destination
        # against the page there (Process #175). Nothing else drives that
        # refusal through the console over a real page.
        $discards = $collideMove + @(
            '--raw-text', '    # Kept for callers that ask for a share rather than a rate.'
        )
        $refused = Invoke-Checked -Stage 'draft collide destination refused' -Expect 1 -Capture -CommandLine $discards
        if (-not (($refused -join "`n").Contains('the destination text does not keep'))) {
            Write-Host 'stage failed: draft collide destination refused'
            Write-Host 'expected a refusal naming what the destination text drops; mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $discards)"
            exit 1
        }
        # A second correct from the same role rewriting the word its own
        # correct already rewrites: the two edit the same words, so they do
        # not compose, and `mark` refuses at placing time what the fold would
        # refuse at the fold (Process #390, #397). A move cannot be the second
        # mark here -- its destination keeps every word of the paragraph, so
        # it only inserts, and the correct rewrites one word.
        $sameWords = $Launcher + @(
            $Cmd.mark, '--edit-copy', $CollideCopyFile, '--address', 'rate.py@b1',
            '--instruction', 'correct',
            '--false', 'never above one', '--true', 'never past one',
            '--reason', 'past names the bound the division never crosses',
            '--cite', 'rate.py:7', '--repo', $OriginalDir
        )
        $refused = Invoke-Checked -Stage 'draft collide same words refused' -Expect 1 -Capture -AndErrors -CommandLine $sameWords
        if (-not (($refused -join "`n").Contains('edit the same words and do not compose'))) {
            Write-Host 'stage failed: draft collide same words refused'
            Write-Host 'expected a refusal naming the two marks that do not compose; mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $sameWords)"
            exit 1
        }
        # The moved comment run onto the paragraph's last line keeps every
        # word, so the row takes it, and it edits other words of the sentence
        # the correct rewrites -- so the two compose (Process #390). It is
        # placed on a copy of its own, so the collide copy keeps one move, and
        # `write_same_sentence_draft` writes what its draft makes of each page.
        Copy-Item -LiteralPath $CollideCopyFile -Destination $SameSentenceCopyFile
        Invoke-Checked -Stage 'draft collide same sentence mark' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $SameSentenceCopyFile, '--address', 'rate.py@b5',
            '--instruction', 'move', '--from', 'rate.py@b5', '--to', 'rate.py@b1',
            '--change', '    # Kept for callers that ask for a share rather than a rate.',
            '--reason', "share's comment says what rate's does, and belongs with it",
            '--cite', 'rate.py:11', '--repo', $OriginalDir,
            '--raw-text', "@$(Join-Path $Run 'collide-same-sentence.txt')"
        ))
        Invoke-Checked -Stage 'draft collide same sentence' -CommandLine ($Launcher + @(
            $Cmd.proof, '--copy', $SameSentenceCopyFile, '--repo', $OriginalDir,
            '--out', $SameSentenceDraftDir
        ))
        New-Item -ItemType Directory -Path $SameSentenceExpectedDir | Out-Null
        Invoke-Checked -Stage 'draft collide same sentence expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_same_sentence_draft; write_same_sentence_draft(Path(sys.argv[1]))',
            $SameSentenceExpectedDir
        )
        Invoke-Checked -Stage 'draft collide same sentence diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $SameSentenceExpectedDir, $SameSentenceDraftDir
        )
        # And the same comment ABOVE the paragraph edits no line the correct
        # edits, so the two compose into that role's one side and the draft
        # lands both: the moved comment arrives and the correction stands.
        # `write_collide_draft` writes what that makes of each page.
        Invoke-Checked -Stage 'draft collide mark' -CommandLine ($collideMove + @(
            '--raw-text', "@$(Join-Path $Run 'collide-raw-text.txt')"
        ))
        Invoke-Checked -Stage 'draft collide' -CommandLine ($Launcher + @(
            $Cmd.proof, '--copy', $CollideCopyFile, '--repo', $OriginalDir,
            '--out', $CollideDraftDir
        ))
        New-Item -ItemType Directory -Path $CollideExpectedDir | Out-Null
        Invoke-Checked -Stage 'draft collide expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_collide_draft; write_collide_draft(Path(sys.argv[1]))',
            $CollideExpectedDir
        )
        Invoke-Checked -Stage 'draft collide diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $CollideExpectedDir, $CollideDraftDir
        )
        # mark-defects T25, smoke T8: a drop across a line break joins the text
        # either side onto one line. `$WrapCopyFile` was copied right after
        # `stage open 4` before `mark` modified ownership-context's copy, so it
        # carries this one drop alone, and its draft of rate.py is compared
        # with smoke_fixture.py's WRAP_RATE_DRAFT: the paragraph rewrapped to
        # b1's widest before it.
        $wrapCopy = $WrapCopyFile
        New-Item -ItemType Directory -Path $WrapExpectedDir | Out-Null
        Invoke-Checked -Stage 'wrap plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_wrap_plant; write_wrap_plant(Path(sys.argv[1]), Path(sys.argv[2]))',
            $Run, $WrapExpectedDir
        )
        Invoke-Checked -Stage 'wrap drop' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $wrapCopy, '--address', 'rate.py@b1',
            '--instruction', 'drop', '--drop', "@$(Join-Path $Run 'wrap-drop.txt')",
            '--reason', 'what the guard tests is said by the code below it',
            '--cite', 'rate.py:5', '--repo', $OriginalDir
        ))
        Invoke-Checked -Stage 'wrap draft' -CommandLine ($Launcher + @(
            $Cmd.proof, '--copy', $wrapCopy, '--repo', $OriginalDir, '--out', $WrapDraftDir
        ))
        Invoke-Checked -Stage 'wrap diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $WrapExpectedDir, $WrapDraftDir
        )
    }
    # One `collate` over all four copies, writing the master proof and the
    # turn's batch. The plant's disagreements make this exit 4 (escalation
    # outranks re-read in `collate`'s own exit-code contract) rather than 0;
    # `turn` below is the other stage that `-Expect`s something else.
    #
    # Before it folds, the two human questions `check` named are answered
    # (Process #197, #198). `human` records the author's answers in the TOML
    # answers file; `collate --human` still rolls the round back while a query
    # stands, exit 5, printing each question with its answer and writing
    # nothing. block-context then replaces each query as `REPLACED_MARKS` says
    # -- `mark --withdraw`, then the marks it files in its place: for the code concern answered `add a TODO`, a correct of
    # the docstring and the TODO's add in the margin of `global CALLS`
    # (Process #199) -- `check` passes its copy, and `collate` folds.
    collate = {
        # The jacket names the stage's row, binder and copies, so collate is
        # handed the stage and nothing it folds.
        $collateLine = $Launcher + @(
            $Cmd.collate, '--jacket', $JacketFile, '--stage', '4',
            '--proof-out', $Proof0File, '--batch-out', $Batch1File,
            '--human', $HumanFile
        )
        $shownHuman = Invoke-Checked -Stage 'human show collate' -Capture -CommandLine ($Launcher + @(
            $Cmd.human, '--jacket', $JacketFile, '--stage', '4', '--show'
        ))
        $shownText = $shownHuman -join "`n"
        if (-not ($shownText.Contains('fib.py@a1') -and $shownText.Contains('store.py@b5') -and $shownText.Contains('(unanswered)'))) {
            Write-Host 'stage failed: human show collate'
            Write-Host 'expected pending human questions for fib.py@a1 and store.py@b5; human --show printed:'
            $shownHuman | Out-Host
            exit 1
        }
        $humanRows = Invoke-Checked -Stage 'human rows collate' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import emit_human_rows; emit_human_rows("collate")'
        )
        foreach ($row in $humanRows) {
            $parts = $row -split "`t", 4
            $hRole, $hAt, $hAnswer = $parts[0], $parts[1], $parts[3]
            Invoke-Checked -Stage "human record $hAt" -CommandLine ($Launcher + @(
                $Cmd.human, '--human', $HumanFile, '--jacket', $JacketFile, '--stage', '4',
                '--at', $hAt, '--role', $hRole, '--answer', $hAnswer
            ))
        }
        $printed = Invoke-Checked -Stage 'collate asks the human' -Expect 5 -Capture -CommandLine $collateLine
        Assert-Lines -Stage 'collate asks the human' -Printed $printed -CommandLine $collateLine -Expected @(
            Get-HumanLines -Stage 'collate' -As 'answered' -Tail '{role} replaces this query with its mark or answer'
        )
        Assert-NotWritten -Stage 'collate asks the human' -Paths @($Proof0File, $Batch1File)
        $replacedLines = @(Invoke-Checked -Stage 'replaced marks args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_replaced_marks; emit_replaced_marks(Path(sys.argv[1]))',
            $Run
        ))
        $withdrawn = @{}
        foreach ($rec in (Split-Records $replacedLines)) {
            $rQuery, $rRole, $rAddr = $rec[0], $rec[1], $rec[2]
            $rFlags = @($rec | Select-Object -Skip 3)
            if (-not $withdrawn.ContainsKey("$rRole|$rQuery")) {
                Invoke-Checked -Stage "replace $rQuery $rRole query" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $CopyFile[$rRole], '--address', $rQuery,
                    '--withdraw', '--instruction', 'query'
                ))
                $withdrawn["$rRole|$rQuery"] = $true
            }
            Invoke-Checked -Stage "replace $rQuery $rRole at $rAddr" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $CopyFile[$rRole], '--address', $rAddr
            ) + $rFlags + @('--repo', $OriginalDir))
        }
        Invoke-Checked -Stage 'check block-context replaced' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $CopyFile['block-context'], '--binder', $ReceivedFile['block-context'],
            '--human', $HumanFile
        ))
        Invoke-Checked -Stage 'collate' -Expect 4 -CommandLine $collateLine
        $rateDiff3 = Join-Path (Join-Path (Join-Path $Run 'proof_4') 'views') 'rate.py.diff3'
        Assert-Exists -Stage 'collate pre-close proof_4 rate.py.diff3' -Path $rateDiff3
        $rateDiff3Text = Get-Content -LiteralPath $rateDiff3 -Raw
        Assert-ContainsAll -Stage 'collate pre-close proof_4 rate.py.diff3' -Text $rateDiff3Text -Needles @(
            '<<<<<<< conflict', '||||||| base', '======= block-context', '======= function-context'
        ) -Context $rateDiff3
        # Process #178, beside the main line: the same fixture written to a
        # second checkout, gathered, built into a jacket, and opened. Standing
        # in for ownership-context's own copy, it is one copy from another
        # tree, whose addresses answer to another address space, and the round
        # rolls back.
        New-Item -ItemType Directory -Path $OtherDir | Out-Null
        Invoke-Checked -Stage 'other fixture' -CommandLine @(
            'uv', 'run', 'python', '-c',
            $WriteFixtures,
            $OtherDir
        )
        Initialize-Checkout -Stage 'other fixture' -Dir $OtherDir
        Invoke-Checked -Stage 'other gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $OtherDir, '--out', $OtherBinderFile,
            (Join-Path $OtherDir 'fib.py'), (Join-Path $OtherDir 'rate.py'),
            (Join-Path $OtherDir 'store.py'), (Join-Path $OtherDir 'tally.py')
        ))
        New-Item -ItemType Directory -Path $OtherRun | Out-Null
        Invoke-Checked -Stage 'other topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $OtherBinderFile, '--run', $OtherRun,
            '--ref', 'HEAD', '--repo', $OtherDir,
            'fib.py', 'rate.py', 'store.py', 'tally.py',
            '--stage', '4=ownership-context'
        ))
        Invoke-Checked -Stage 'other open' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $OtherJacketFile, '--stage', '4',
            '--repo', $OtherDir
        ))
        $otherCopy = (Get-StageEntry -Name '4' -Jacket $OtherJacketFile).Copies[0]
        Copy-Item -LiteralPath $CopyFile['ownership-context'] -Destination $KeptCopyFile
        Copy-Item -LiteralPath $otherCopy -Destination $CopyFile['ownership-context']
        $mismatched = $Launcher + @(
            $Cmd.collate, '--jacket', $JacketFile, '--stage', '4',
            '--proof-out', $OtherProofFile,
            '--batch-out', $OtherBatchFile
        )
        $refused = Invoke-Checked -Stage 'collate from two trees refused' -Expect 1 -Capture -CommandLine $mismatched
        Copy-Item -LiteralPath $KeptCopyFile -Destination $CopyFile['ownership-context']
        $treeRefusal = $refused | Where-Object { $_.Contains('copy and binder name different gathered trees') }
        if (-not ($treeRefusal -match '/other' -and $treeRefusal -match '/original')) {
            Write-Host 'stage failed: collate from two trees refused'
            Write-Host 'expected a refusal naming the two trees; collate printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $mismatched)"
            exit 1
        }
        foreach ($written in @($OtherProofFile, $OtherBatchFile)) {
            if (Test-Path -LiteralPath $written) {
                Write-Host 'stage failed: collate from two trees refused'
                Write-Host "a rolled-back collate wrote $written"
                exit 1
            }
        }
        # Process #187 and Process #443, beside the main line: a move into a
        # file the binder never gathered. `write_ungathered_notes` writes only
        # `notes.py` and `.txt` inputs; every ruling goes through `mark`. First
        # assert `mark` refuses a destination text dropping 'report', then
        # place a destination text keeping all words, pass `check`, fold via
        # `collate` and `disposition`, close via `stage close`, and run
        # `proof --jacket` so `original_binder.json` grows to include notes.py.
        New-Item -ItemType Directory -Path $UngatheredDir | Out-Null
        Invoke-Checked -Stage 'ungathered fixture' -CommandLine @(
            'uv', 'run', 'python', '-c',
            $WriteFixtures,
            $UngatheredDir
        )
        # Write `notes.py` before committing so it is tracked at HEAD (and
        # visible in replay worktrees) while omitted from gather and scope.
        Invoke-Checked -Stage 'ungathered notes' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_ungathered_notes; write_ungathered_notes(Path(sys.argv[1]), Path(sys.argv[2]))',
            $UngatheredDir, $Run
        )
        Initialize-Checkout -Stage 'ungathered fixture' -Dir $UngatheredDir
        Invoke-Checked -Stage 'ungathered gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $UngatheredDir, '--out', $UngatheredBinderFile,
            (Join-Path $UngatheredDir 'fib.py'), (Join-Path $UngatheredDir 'rate.py'),
            (Join-Path $UngatheredDir 'store.py'), (Join-Path $UngatheredDir 'tally.py')
        ))
        New-Item -ItemType Directory -Path $UngatheredRun | Out-Null
        Invoke-Checked -Stage 'ungathered topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $UngatheredBinderFile, '--run', $UngatheredRun,
            '--ref', 'HEAD', '--repo', $UngatheredDir,
            'fib.py', 'rate.py', 'store.py', 'tally.py',
            '--stage', '4=block-context'
        ))
        Invoke-Checked -Stage 'ungathered open' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $UngatheredJacketFile, '--stage', '4',
            '--repo', $UngatheredDir
        ))
        $ungatheredEntry = Get-StageEntry -Name '4' -Jacket $UngatheredJacketFile
        $ungatheredCopy = $ungatheredEntry.Copies[0]
        $ungatheredSnippetLine = @(Invoke-Checked -Stage 'ungathered snippet line' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import UNGATHERED_SNIPPET_LINE; print(UNGATHERED_SNIPPET_LINE)'
        ))[0]
        $ungatheredOrigin = ''
        $ungatheredLine = 0
        $ungatheredDoc = Get-Content -LiteralPath $ungatheredCopy -Raw | ConvertFrom-Json
        foreach ($sheet in $ungatheredDoc.sheets) {
            foreach ($slot in $sheet.marks) {
                if ($slot.raw_text -ceq $ungatheredSnippetLine) {
                    $ungatheredOrigin = $slot.address
                    $ungatheredLine = (Get-Content -LiteralPath (Join-Path $UngatheredDir 'store.py')).IndexOf($ungatheredSnippetLine) + 1
                    continue
                }
                $pageName = ($slot.address -split '@')[0]
                Invoke-Checked -Stage "ungathered clean $($slot.address)" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $ungatheredCopy, '--address', $slot.address,
                    '--instruction', 'clean', '--cite', "${pageName}:1", '--repo', $UngatheredDir
                ))
            }
        }
        $badRawFile = Join-Path $Run 'ungathered-bad-raw.txt'
        $goodRawFile = Join-Path $Run 'ungathered-good-raw.txt'
        $snippetFile = Join-Path $Run 'ungathered-snippet.txt'
        $ungatheredBad = $Launcher + @(
            $Cmd.mark, '--edit-copy', $ungatheredCopy, '--address', $ungatheredOrigin,
            '--instruction', 'move', '--from', $ungatheredOrigin, '--to', 'notes.py@b1',
            '--change', "@$snippetFile", '--raw-text', "@$badRawFile",
            '--reason', 'the note belongs with the count it describes',
            '--cite', "store.py:$ungatheredLine", '--repo', $UngatheredDir
        )
        $refused = Invoke-Checked -Stage 'mark move into ungathered file refused' -Expect 1 -Capture -CommandLine $ungatheredBad
        if (-not (($refused -join "`n").Contains("the destination text does not keep 'report'"))) {
            Write-Host 'stage failed: mark move into ungathered file refused'
            Write-Host "expected refusal containing `"the destination text does not keep 'report'`"; mark printed:"
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $ungatheredBad)"
            exit 1
        }
        Invoke-Checked -Stage 'mark move into ungathered file' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $ungatheredCopy, '--address', $ungatheredOrigin,
            '--instruction', 'move', '--from', $ungatheredOrigin, '--to', 'notes.py@b1',
            '--change', "@$snippetFile", '--raw-text', "@$goodRawFile",
            '--reason', 'the note belongs with the count it describes',
            '--cite', "store.py:$ungatheredLine", '--repo', $UngatheredDir
        ))
        Invoke-Checked -Stage 'ungathered check' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $ungatheredCopy, '--binder', $ungatheredEntry.Received[0]
        ))
        Invoke-Checked -Stage 'ungathered collate' -Expect 3 -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $UngatheredJacketFile, '--stage', '4',
            '--proof-out', $UngatheredProofFile, '--batch-out', $UngatheredBatchFile
        ))
        Assert-NotWritten -Stage 'ungathered collate' -Paths @($UngatheredBatchFile)
        Invoke-Checked -Stage 'ungathered disposition' -CommandLine ($Launcher + @(
            $Cmd.disposition, '--proof', $UngatheredProofFile,
            '--proof-out', $UngatheredClosedProofFile, '--out', $UngatheredChiefFile,
            '--address', $ungatheredOrigin, '--to', 'notes.py@b1',
            '--ruling', 'taken_in', '--side', 'block-context',
            '--reason', 'the note belongs with the count it describes'
        ))
        Invoke-Checked -Stage 'ungathered stage close' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $UngatheredJacketFile, '--stage', '4',
            '--chief', $UngatheredChiefFile
        ))
        Invoke-Checked -Stage 'ungathered proof' -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $UngatheredJacketFile, '--repo', $UngatheredDir,
            '--out', $UngatheredOutDir
        ))
        $grownBinder = Get-Content -LiteralPath (Join-Path $UngatheredRun 'original_binder.json') -Raw | ConvertFrom-Json
        $grownPages = @($grownBinder.pages | ForEach-Object { $_.path })
        if ($grownPages -notcontains 'notes.py') {
            Write-Host 'stage failed: ungathered proof'
            Write-Host "expected original_binder.json to include notes.py; found: $($grownPages -join ', ')"
            exit 1
        }
    }
    # The first turn. Every answer is filed via `diff_mark` from `ANSWERS` and
    # `PROPOSED` cleans in smoke_fixture.py, with multi-line/change prose read
    # from `.txt` files written by `write_turn_texts`.
    turn = {
        Invoke-Checked -Stage 'turn texts' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_turn_texts; write_turn_texts(Path(sys.argv[1]))',
            $Run
        )
        # Inspect an escalated slot with `diff_mark --show` and confirm diff3 markers print.
        $shown = Invoke-Checked -Stage 'diff_mark show fib.py@c1' -Capture -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $Batch1File, '--role', 'block-context',
            '--address', 'fib.py@c1', '--show'
        ))
        $shownText = $shown -join "`n"
        Assert-ContainsAll -Stage 'diff_mark show fib.py@c1' -Text $shownText -Needles @(
            '<<<<<<< conflict', '||||||| base', '======= '
        ) -Context 'diff_mark output'
        $answerFile = @{}
        foreach ($role in $Roles) {
            $answerFile[$role] = Join-Path $Run "answers-$role.json"
        }
        $turn1Lines = @(Invoke-Checked -Stage 'turn1 args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_turn_commands; emit_turn_commands(Path(sys.argv[1]), "turn1")',
            $Run
        ))
        foreach ($rec in (Split-Records $turn1Lines)) {
            $rRole = $rec[0]
            $rFlags = @($rec | Select-Object -Skip 1)
            Invoke-Checked -Stage "diff_mark turn1 $rRole $($rFlags[1])" -CommandLine ($Launcher + @(
                $Cmd.diff_mark, '--sent', $Batch1File, '--answers', $answerFile[$rRole],
                '--role', $rRole
            ) + $rFlags)
        }
        foreach ($role in $Roles) {
            $checkAnswers = $Launcher + @(
                $Cmd.check, '--answers', $answerFile[$role], '--sent', $Batch1File,
                '--role', $role
            )
            if ($role -ne 'block-context') {
                Invoke-Checked -Stage "check answers $role" -CommandLine $checkAnswers
                continue
            }
            $printed = Invoke-Checked -Stage "check answers $role asks the human" -Expect 5 -Capture -CommandLine $checkAnswers
            Assert-Lines -Stage "check answers $role asks the human" -Printed $printed -CommandLine $checkAnswers -Expected @(
                Get-HumanLines -Stage 'turn' -As 'asks' -Tail "this is the role's part done -- hand the copy back, and the task agent asks it"
            )
        }
        # Refuse a bad cite directly through `diff_mark` before writing.
        $badDiffMark = $Launcher + @(
            $Cmd.diff_mark, '--sent', $Batch1File, '--answers', $BadCiteDiffMarkFile,
            '--role', 'block-context', '--address', 'fib.py@a2',
            '--instruction', 'query', '--shape', 'outside-my-role',
            '--attempted', 'read the added docstring against wrapper',
            '--settles', 'function-context',
            '--reason', 'bad cite refusal probe',
            '--cite', 'fib.py:999'
        )
        $refused = Invoke-Checked -Stage 'diff_mark bad cite refused' -Expect 1 -Capture -CommandLine $badDiffMark
        if (-not (($refused -join "`n").Contains('names a line past the end of the file'))) {
            Write-Host 'stage failed: diff_mark bad cite refused'
            Write-Host 'expected a refusal naming the cite that does not resolve; diff_mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $badDiffMark)"
            exit 1
        }
        Assert-NotWritten -Stage 'diff_mark bad cite refused' -Paths @($BadCiteDiffMarkFile)
        # Process #181, beside the main line: tamper a copy of the real
        # `{role: [...]}` file so `check --answers` and `turn` refuse it too.
        Invoke-Checked -Stage 'plant-bad-cite' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import tamper_bad_cite_answers; tamper_bad_cite_answers(Path(sys.argv[1]), Path(sys.argv[2]))',
            $answerFile['block-context'], $BadCiteAnswersFile
        )
        $badCheck = $Launcher + @(
            $Cmd.check, '--answers', $BadCiteAnswersFile, '--sent', $Batch1File,
            '--role', 'block-context'
        )
        $refused = Invoke-Checked -Stage 'check answers bad cite refused' -Expect 1 -Capture -CommandLine $badCheck
        if (-not (($refused -join "`n").Contains('names a line past the end of the file'))) {
            Write-Host 'stage failed: check answers bad cite refused'
            Write-Host 'expected a refusal naming the cite that does not resolve; check printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $badCheck)"
            exit 1
        }
        $badAnswers = foreach ($role in $Roles) {
            '--answers', ($role -eq 'block-context' ? "$role=$BadCiteAnswersFile" : "$role=$($answerFile[$role])")
        }
        $badTurn = $Launcher + @($Cmd.turn, '--proof', $Proof0File) + $badAnswers + @(
            '--proof-out', $BadCiteProofFile, '--batch-out', $BadCiteBatchFile
        )
        $refused = Invoke-Checked -Stage 'turn bad cite refused' -Expect 1 -Capture -CommandLine $badTurn
        if (-not (($refused -join "`n").Contains('names a line past the end of the file'))) {
            Write-Host 'stage failed: turn bad cite refused'
            Write-Host 'expected a refusal naming the cite that does not resolve; turn printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $badTurn)"
            exit 1
        }
        Assert-NotWritten -Stage 'turn bad cite refused' -Paths @($BadCiteProofFile, $BadCiteBatchFile)
        $answers = foreach ($role in $Roles) { '--answers', "$role=$($answerFile[$role])" }
        $turnLine = $Launcher + @(
            $Cmd.turn, '--proof', $Proof0File
        ) + $answers + @(
            '--proof-out', $Proof1File, '--batch-out', $Batch2File, '--human', $HumanFile
        )
        $humanTurnRows = Invoke-Checked -Stage 'human rows turn' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import emit_human_rows; emit_human_rows("turn")'
        )
        foreach ($row in $humanTurnRows) {
            $parts = $row -split "`t", 4
            $hRole, $hAt, $hAnswer = $parts[0], $parts[1], $parts[3]
            Invoke-Checked -Stage "human record turn $hAt" -CommandLine ($Launcher + @(
                $Cmd.human, '--human', $HumanFile, '--from-proof', $Proof0File,
                '--sent', $Batch1File,
                '--from-answers', "block-context=$($answerFile['block-context'])",
                '--at', $hAt, '--role', $hRole, '--answer', $hAnswer
            ))
        }
        $printed = Invoke-Checked -Stage 'turn asks the human' -Expect 5 -Capture -CommandLine $turnLine
        Assert-Lines -Stage 'turn asks the human' -Printed $printed -CommandLine $turnLine -Expected @(
            Get-HumanLines -Stage 'turn' -As 'answered' -Tail '{role} replaces this query with its mark or answer'
        )
        Assert-NotWritten -Stage 'turn asks the human' -Paths @($Proof1File, $Batch2File)
        $replaceTurnLines = @(Invoke-Checked -Stage 'replace answers args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_turn_commands; emit_turn_commands(Path(sys.argv[1]), "replace-answers")',
            $Run
        ))
        foreach ($rec in (Split-Records $replaceTurnLines)) {
            $rRole = $rec[0]
            $rFlags = @($rec | Select-Object -Skip 1)
            Invoke-Checked -Stage "diff_mark replace $rRole $($rFlags[1])" -CommandLine ($Launcher + @(
                $Cmd.diff_mark, '--sent', $Batch1File, '--answers', $answerFile[$rRole],
                '--role', $rRole
            ) + $rFlags)
        }
        Invoke-Checked -Stage 'check answers block-context replaced' -CommandLine ($Launcher + @(
            $Cmd.check, '--answers', $answerFile['block-context'], '--sent', $Batch1File,
            '--role', 'block-context', '--human', $HumanFile
        ))
        Invoke-Checked -Stage 'turn' -Expect 4 -CommandLine $turnLine
    }
    # The second turn, over the batch the first one wrote. Every answer is
    # filed via `diff_mark` from `ANSWERS2`.
    turn2 = {
        $answerFile = @{}
        foreach ($role in $Roles) {
            $answerFile[$role] = Join-Path $Run "answers2-$role.json"
        }
        $turn2Lines = @(Invoke-Checked -Stage 'turn2 args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_turn_commands; emit_turn_commands(Path(sys.argv[1]), "turn2")',
            $Run
        ))
        foreach ($rec in (Split-Records $turn2Lines)) {
            $rRole = $rec[0]
            $rFlags = @($rec | Select-Object -Skip 1)
            Invoke-Checked -Stage "diff_mark turn2 $rRole $($rFlags[1])" -CommandLine ($Launcher + @(
                $Cmd.diff_mark, '--sent', $Batch2File, '--answers', $answerFile[$rRole],
                '--role', $rRole
            ) + $rFlags)
        }
        foreach ($role in $Roles) {
            Invoke-Checked -Stage "check answers2 $role" -CommandLine ($Launcher + @(
                $Cmd.check, '--answers', $answerFile[$role], '--sent', $Batch2File,
                '--role', $role
            ))
        }
        $answers = foreach ($role in $Roles) { '--answers', "$role=$($answerFile[$role])" }
        Invoke-Checked -Stage 'turn2' -Expect 4 -CommandLine ($Launcher + @(
            $Cmd.turn, '--proof', $Proof1File
        ) + $answers + @(
            '--proof-out', $TurnTwoProofFile, '--batch-out', $Batch3File
        ))
    }
    # `disposition` applies each chief ruling sequentially from `DISPOSITIONS`
    # and `ENDS`, reading recast prose from `.txt` files written by
    # `write_disposition_texts`. The final ruling writes `$Stage4ChiefFile` for
    # `stage close --chief`, which builds `<run>/proof_4/`.
    disposition = {
        Invoke-Checked -Stage 'disposition texts' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_disposition_texts; write_disposition_texts(Path(sys.argv[1]))',
            $Run
        )
        $stage4Lines = @(Invoke-Checked -Stage 'disposition stage4 args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_disposition_commands; emit_disposition_commands(Path(sys.argv[1]), "stage4")',
            $Run
        ))
        $stage4Recs = Split-Records $stage4Lines
        $curProof = $TurnTwoProofFile
        for ($i = 0; $i -lt $stage4Recs.Count; $i++) {
            $nextProof = if ($i -eq $stage4Recs.Count - 1) { $PlacedFile } else { Join-Path $Run "placed-$i.json" }
            $expect = if ($i -lt 6) { 4 } else { 3 }
            Invoke-Checked -Stage "disposition stage4 $i $($stage4Recs[$i][1])" -Expect $expect -CommandLine ($Launcher + @(
                $Cmd.disposition, '--proof', $curProof, '--proof-out', $nextProof
            ) + $stage4Recs[$i])
            $curProof = $nextProof
        }
        $endsLines = @(Invoke-Checked -Stage 'disposition ends args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_disposition_commands; emit_disposition_commands(Path(sys.argv[1]), "ends")',
            $Run
        ))
        $endsRecs = Split-Records $endsLines
        for ($i = 0; $i -lt $endsRecs.Count; $i++) {
            $isLast = $i -eq ($endsRecs.Count - 1)
            $nextProof = if ($isLast) { $FinalFile } else { Join-Path $Run "final-$i.json" }
            $outArgs = if ($isLast) { @('--out', $Stage4ChiefFile) } else { @() }
            $expect = if ($isLast) { 0 } else { 3 }
            Invoke-Checked -Stage "disposition ends $i $($endsRecs[$i][1])" -Expect $expect -CommandLine ($Launcher + @(
                $Cmd.disposition, '--proof', $curProof, '--proof-out', $nextProof
            ) + $outArgs + $endsRecs[$i])
            $curProof = $nextProof
        }
        $early = $Launcher + @(
            $Cmd.stage, 'open', '--jacket', $JacketFile, '--stage', $SecondStage,
            '--repo', $OriginalDir
        )
        $refused = Invoke-Checked -Stage 'stage open 5 before 4 closes refused' -Expect 1 -Capture -AndErrors -CommandLine $early
        if (-not (($refused -join "`n").Contains('not closed'))) {
            Write-Host 'stage failed: stage open 5 before 4 closes refused'
            Write-Host 'expected a refusal naming the stage that has not closed; stage open printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $early)"
            exit 1
        }
        Invoke-Checked -Stage 'stage close 4' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $JacketFile, '--stage', '4', '--chief', $Stage4ChiefFile
        ))
        Assert-Exists -Stage 'stage close 4' -Path (Join-Path $Run 'proof_4')
        Assert-Exists -Stage 'stage close 4' -Path (Join-Path (Join-Path $Run 'proof_4') 'pages')
        Assert-Exists -Stage 'stage close 4' -Path (Join-Path (Join-Path $Run 'proof_4') 'views')
        Assert-Exists -Stage 'stage close 4' -Path (Join-Path (Join-Path $Run 'proof_4') 'imprimatur.json')
    }
    # `stage open 5` builds the second stage's tree: a worktree of the
    # pre-edit commit with the first stage's closed proof set over it through
    # the write end, so a docket the write end refuses stops the smoke here.
    # The diff is the assertion: `write_expected` writes the text
    # smoke_fixture.py says the plant makes land, and git compares each page
    # with the tree's, with core.autocrlf off so a line ending that differs is
    # a difference. Exit 0 means the first stage set exactly what was planted.
    # On a difference it also prints the original against the tree, so a
    # reader sees what the chain did.
    diff = {
        Invoke-Checked -Stage 'stage open 5' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $JacketFile, '--stage', $SecondStage,
            '--repo', $OriginalDir
        ))
        $root = (Get-StageEntry -Name $SecondStage).Root
        New-Item -ItemType Directory -Path $ExpectedDir | Out-Null
        Invoke-Checked -Stage 'expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_expected; write_expected(Path(sys.argv[1]))',
            $ExpectedDir
        )
        foreach ($page in (Get-ChildItem -LiteralPath $ExpectedDir -File)) {
            $set = Join-Path $root $page.Name
            Invoke-Checked -Stage "diff $($page.Name)" -CommandLine @(
                'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
                $page.FullName, $set
            ) -OnFailure {
                Write-Host 'what the chain did -- the original against the tree:'
                & git -c core.autocrlf=false --no-pager diff --no-index -- (Join-Path $OriginalDir $page.Name) $set | Out-Host
            }
        }
    }
    # The second stage, which reads what the first one closed on. Its row
    # says `reads = "revise:4"`, so the tree `stage open` built for it at the
    # diff stage is the first stage's closed proof set over the pre-edit
    # commit, and its binder is gathered there: the addresses are the
    # revise's own and not the original's. The one role corrects a paragraph
    # the first stage already corrected, so the correction is measured
    # against the revised text. Every other prose place is cleaned -- fib.py's
    # from the plant's list, and the scope's other pages as the copy holds
    # them, since the stage's binder holds the whole scope -- and the diff at
    # the compacting stage, in the tree that stage opens on, is what says the
    # revise still carries the paragraphs nobody changed.
    second = {
        $entry = Get-StageEntry -Name $SecondStage
        $secondCopy = $entry.Copies[0]
        $root = $entry.Root
        Invoke-Checked -Stage 'second plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_second_plant; write_second_plant(Path(sys.argv[1]))',
            $Run
        )
        Invoke-Checked -Stage 'second correct' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $secondCopy, '--address', 'fib.py@a0',
            '--instruction', 'correct',
            '--false', "@$(Join-Path $Run 'second-a0-false.txt')",
            '--true', "@$(Join-Path $Run 'second-a0-true.txt')",
            '--reason', 'what the count is for is the point, not that it happens',
            '--cite', 'fib.py:1', '--repo', $root
        ))
        $secondClean = @(Get-Content -LiteralPath (Join-Path $Run 'second-clean.txt') | Where-Object { $_ -ne '' })
        $others = @((Get-Content -LiteralPath $secondCopy -Raw | ConvertFrom-Json).sheets |
            ForEach-Object { $_.marks } | ForEach-Object { $_.address } |
            Where-Object { -not $_.StartsWith('fib.py@') })
        foreach ($address in @($secondClean) + $others) {
            Invoke-Checked -Stage "second clean $address" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $secondCopy, '--address', $address,
                '--instruction', 'clean', '--cite', "$(($address -split '@')[0]):1", '--repo', $root
            ))
        }
        Invoke-Checked -Stage 'second check' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $secondCopy, '--binder', $entry.Received[0]
        ))
        Invoke-Checked -Stage 'second collate' -Expect 4 -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $JacketFile, '--stage', $SecondStage,
            '--proof-out', $SecondCollatedFile, '--batch-out', $SecondBatchFile
        ))
        Assert-NotWritten -Stage 'second collate' -Paths @($SecondBatchFile)
        $secondDispLines = @(Invoke-Checked -Stage 'second disposition args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_disposition_commands; emit_disposition_commands(Path(sys.argv[1]), "second")',
            $Run
        ))
        $secondDispRec = (Split-Records $secondDispLines)[0]
        Invoke-Checked -Stage 'second disposition' -CommandLine ($Launcher + @(
            $Cmd.disposition, '--proof', $SecondCollatedFile,
            '--proof-out', $SecondProofFile, '--out', $SecondChiefFile
        ) + $secondDispRec)
        Invoke-Checked -Stage 'stage close 5' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $JacketFile, '--stage', $SecondStage,
            '--chief', $SecondChiefFile
        ))
        Assert-Exists -Stage 'stage close 5' -Path (Join-Path $Run 'proof_5')
        Assert-Exists -Stage 'stage close 5' -Path (Join-Path (Join-Path $Run 'proof_5') 'pages')
        Assert-Exists -Stage 'stage close 5' -Path (Join-Path (Join-Path $Run 'proof_5') 'views')
        Assert-Exists -Stage 'stage close 5' -Path (Join-Path (Join-Path $Run 'proof_5') 'imprimatur.json')
    }
    # The compacting stage (Process #193), reading the second stage's revise
    # as its row says, since a jacket's stages are one chain. `stage open`
    # builds that tree, and the second stage's diff is read there first:
    # fib.py is what `write_second_expected` writes and every other page is
    # as the first stage left it. The stage is dealt the `b` and `c` places
    # over its cap and nothing else -- the two in store.py's last function,
    # whose prose the plant wrote on both sides of the cap -- and the copy is
    # what says so -- with rate.py@b1, three lines as the first stage left it,
    # since the stage's binder holds the whole scope. The role condenses one
    # of store.py's with a `patch` quoting the whole paragraph and leaves the
    # other two at length with a `clean` carrying the reason, which is what
    # compact.md asks of a paragraph that cannot come under the cap. A
    # `correct` there is refused by `mark`, naming the stage.
    compacting = {
        $plantDealt = @(Invoke-Checked -Stage 'compacting dealt' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import DEALT; print("\n".join(DEALT))'
        ))
        $plantMeta = @(Invoke-Checked -Stage 'compacting meta' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from smoke_fixture import PATCHED, KEPT, KEPT_AT_LENGTH, RATE_KEPT, RATE_KEPT_AT_LENGTH, REFUSED_INSTRUCTION; print("\n".join([PATCHED, KEPT, KEPT_AT_LENGTH, RATE_KEPT, RATE_KEPT_AT_LENGTH, REFUSED_INSTRUCTION]))'
        ))
        $plant = [pscustomobject]@{
            dealt = $plantDealt
            patched = $plantMeta[0]
            kept = $plantMeta[1]
            reason = $plantMeta[2]
            rate_kept = $plantMeta[3]
            rate_reason = $plantMeta[4]
            refused = $plantMeta[5]
        }
        Invoke-Checked -Stage 'stage open 6' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $JacketFile, '--stage', $CompactingStage,
            '--repo', $OriginalDir
        ))
        $entry = Get-StageEntry -Name $CompactingStage
        $root = $entry.Root
        $secondRoot = (Get-StageEntry -Name $SecondStage).Root
        New-Item -ItemType Directory -Path $SecondExpectedDir | Out-Null
        Invoke-Checked -Stage 'second expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_second_expected; write_second_expected(Path(sys.argv[1]))',
            $SecondExpectedDir
        )
        foreach ($page in (Get-ChildItem -LiteralPath $ExpectedDir -File)) {
            $want = Join-Path $SecondExpectedDir $page.Name
            if (-not (Test-Path -LiteralPath $want)) {
                $want = $page.FullName
            }
            $set = Join-Path $root $page.Name
            Invoke-Checked -Stage "second diff $($page.Name)" -CommandLine @(
                'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
                $want, $set
            ) -OnFailure {
                Write-Host 'what the second stage did -- the revise against its tree:'
                & git -c core.autocrlf=false --no-pager diff --no-index -- (Join-Path $secondRoot $page.Name) $set | Out-Host
            }
        }
        $copy = $entry.Copies[0]
        $held = Get-Content -LiteralPath $copy -Raw | ConvertFrom-Json
        # The deal is the assertion: the copy holds a slot at each place over
        # the cap and at no other, so a stage dealt everything, or nothing,
        # fails here rather than at the diff.
        $slots = @($held.sheets | ForEach-Object { $_.marks } | ForEach-Object { $_.address })
        if (($slots -join ',') -ne ($plant.dealt -join ',')) {
            Write-Host 'stage failed: stage open 6'
            Write-Host "expected slots at $($plant.dealt -join ', '); the copy holds: $($slots -join ', ')"
            Write-Host "copy: $copy"
            exit 1
        }
        if ($held.stage -ne $CompactingStage) {
            Write-Host 'stage failed: stage open 6'
            Write-Host "the copy names stage '$($held.stage)', not '$CompactingStage'"
            exit 1
        }
        # The widened copy, taken before the two rulings below: a role that
        # adds `correct` to its own copy's `admits` gets it past `mark`,
        # which reads that field, so `collate` is what holds the marks to the
        # stage's row. It stands in for the stage's own copy while `collate`
        # reads it, and the copy the stage returns is put back untouched.
        Invoke-Checked -Stage 'plant-widened' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import widen; widen(Path(sys.argv[1]), Path(sys.argv[2]))',
            $copy, $WidenedCopyFile
        )
        Invoke-Checked -Stage 'widened correct placed' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $WidenedCopyFile, '--address', $plant.patched,
            '--instruction', $plant.refused,
            '--false', 'Nothing is ever', '--true', 'Nothing is',
            '--reason', 'the sentence reads shorter', '--cite', 'store.py:40',
            '--repo', $root
        ))
        Invoke-Checked -Stage 'widened clean placed' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $WidenedCopyFile, '--address', $plant.kept,
            '--instruction', 'clean', '--reason', $plant.reason, '--cite', "$(($plant.kept -split '@')[0]):1", '--repo', $root
        ))
        Invoke-Checked -Stage 'widened rate clean placed' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $WidenedCopyFile, '--address', $plant.rate_kept,
            '--instruction', 'clean', '--reason', $plant.rate_reason, '--cite', "$(($plant.rate_kept -split '@')[0]):1", '--repo', $root
        ))
        Copy-Item -LiteralPath $copy -Destination $KeptCompactingCopyFile
        Copy-Item -LiteralPath $WidenedCopyFile -Destination $copy
        $widened = $Launcher + @(
            $Cmd.collate, '--jacket', $JacketFile, '--stage', $CompactingStage,
            '--proof-out', $WidenedProofFile
        )
        $refused = Invoke-Checked -Stage 'collate over a widened copy refused' -Expect 1 -Capture -CommandLine $widened
        Copy-Item -LiteralPath $KeptCompactingCopyFile -Destination $copy
        if (-not (($refused -join "`n").Contains("stage $CompactingStage admits"))) {
            Write-Host 'stage failed: collate over a widened copy refused'
            Write-Host 'expected a refusal naming the stage and what it admits; collate printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $widened)"
            exit 1
        }
        Assert-NotWritten -Stage 'collate over a widened copy refused' -Paths @($WidenedProofFile)
        Invoke-Checked -Stage 'compacting patch' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $copy, '--address', $plant.patched,
            '--instruction', 'patch',
            '--cite', "$(($plant.patched -split '@')[0]):1",
            '--from', "@$(Join-Path $Run 'compacting-from.txt')",
            '--to', "@$(Join-Path $Run 'compacting-to.txt')",
            '--reason', 'three lines state what two state, and the cap is two',
            '--repo', $root
        ))
        Invoke-Checked -Stage 'compacting clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $copy, '--address', $plant.kept,
            '--instruction', 'clean', '--reason', $plant.reason, '--cite', "$(($plant.kept -split '@')[0]):1", '--repo', $root
        ))
        Invoke-Checked -Stage 'compacting rate clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $copy, '--address', $plant.rate_kept,
            '--instruction', 'clean', '--reason', $plant.rate_reason, '--cite', "$(($plant.rate_kept -split '@')[0]):1", '--repo', $root
        ))
        # The instruction the row does not admit. `mark` refuses it as it
        # places, so the copy is left exactly as the two rulings above left
        # it -- which the check below is what proves.
        $notAdmitted = $Launcher + @(
            $Cmd.mark, '--edit-copy', $copy, '--address', $plant.patched,
            '--instruction', $plant.refused,
            '--false', 'Nothing is ever', '--true', 'Nothing is',
            '--reason', 'the sentence reads shorter', '--cite', 'store.py:40',
            '--repo', $root
        )
        $refused = Invoke-Checked -Stage 'compacting correct refused' -Expect 1 -Capture -CommandLine $notAdmitted
        if (-not (($refused -join "`n").Contains("stage $CompactingStage admits"))) {
            Write-Host 'stage failed: compacting correct refused'
            Write-Host 'expected a refusal naming the stage and what it admits; mark printed:'
            $refused | Out-Host
            Write-Host "command: $(Format-CommandLine $notAdmitted)"
            exit 1
        }
        # The binder the role received holds the dealt places alone, and is
        # the one `check` reads (references/compact.md).
        Invoke-Checked -Stage 'compacting check' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $copy, '--binder', $entry.Received[0],
            '--repo', $root
        ))
        # One role read each place, so the patch goes to the chief with no
        # turn to run, as any lone change does (Process #385, #387): collate
        # carries it forward and exits 3, and `disposition` takes it in. The
        # stage closes on that chief copy.
        Invoke-Checked -Stage 'compacting collate' -Expect 3 -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $JacketFile, '--stage', $CompactingStage,
            '--proof-out', $CompactingCollatedFile
        ))
        $compDispLines = @(Invoke-Checked -Stage 'compacting disposition args' -Capture -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import emit_disposition_commands; emit_disposition_commands(Path(sys.argv[1]), "compacting")',
            $Run
        ))
        $compDispRec = (Split-Records $compDispLines)[0]
        Invoke-Checked -Stage 'compacting disposition' -CommandLine ($Launcher + @(
            $Cmd.disposition, '--proof', $CompactingCollatedFile,
            '--proof-out', $CompactingProofFile, '--out', $CompactingChiefFile
        ) + $compDispRec)
        Invoke-Checked -Stage 'stage close 6' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $JacketFile, '--stage', $CompactingStage,
            '--chief', $CompactingChiefFile
        ))
        Assert-Exists -Stage 'stage close 6' -Path (Join-Path $Run 'proof_6')
        Assert-Exists -Stage 'stage close 6' -Path (Join-Path (Join-Path $Run 'proof_6') 'pages')
        Assert-Exists -Stage 'stage close 6' -Path (Join-Path (Join-Path $Run 'proof_6') 'views')
        Assert-Exists -Stage 'stage close 6' -Path (Join-Path (Join-Path $Run 'proof_6') 'imprimatur.json')
    }
    # `proof --jacket` sets the whole run once every stage has closed: the
    # pre-edit commit's tree with each stage's closed proof set over it in
    # topology order, into $ProofDir, which must not exist yet and holds only
    # the pages a proof set and the imprimatur. The diff is against the first stage's expected
    # pages with the second stage's fib.py and the compacting stage's
    # store.py written over them; no later stage opens on the compacting
    # stage's tree, so this is where its page is read. On a difference it
    # also prints the original against the proof.
    proof = {
        Invoke-Checked -Stage 'proof' -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $JacketFile, '--repo', $OriginalDir, '--out', $ProofDir
        ))
        New-Item -ItemType Directory -Path $CompactingExpectedDir | Out-Null
        Invoke-Checked -Stage 'compacting expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_compacted_expected; write_compacted_expected(Path(sys.argv[1]))',
            $CompactingExpectedDir
        )
        New-Item -ItemType Directory -Path (Join-Path $ProofExpectedDir 'pages') | Out-Null
        foreach ($dir in @($ExpectedDir, $SecondExpectedDir, $CompactingExpectedDir)) {
            Copy-Item -Path (Join-Path $dir '*') -Destination (Join-Path $ProofExpectedDir 'pages') -Force
        }
        # Beside the drafts, the record of the docstrings each page's proof let change.
        Invoke-Checked -Stage 'proof imprimatur expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_proof_imprimatur; write_proof_imprimatur(Path(sys.argv[1]))',
            $ProofExpectedDir
        )
        # Under views/, the `.diff` and `.diff3` comparison views `proof --jacket` writes.
        Invoke-Checked -Stage 'proof views expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_proof_views; write_proof_views(Path(sys.argv[1]))',
            $ProofExpectedDir
        )
        Invoke-Checked -Stage 'proof diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $ProofExpectedDir, $ProofDir
        ) -OnFailure {
            Write-Host 'what the run did -- the original against the proof:'
            & git -c core.autocrlf=false --no-pager diff --no-index -- $OriginalDir (Join-Path $ProofDir 'pages') | Out-Host
        }
        # Prove unchanged and check lost sentences on the main multi-file run.
        $mainPages = Join-Path $ProofDir 'pages'
        $provenMain = Invoke-Checked -Stage 'proof prove_unchanged' -Capture -CommandLine ($Launcher + @(
            $Cmd.prove_unchanged, '--drafts', $mainPages, '--repo', $OriginalDir,
            '--imprimatur', (Join-Path $ProofDir 'imprimatur.json'),
            'fib.py', 'rate.py', 'store.py', 'tally.py'
        ))
        if (-not (($provenMain -join "`n").Contains('4 proven.'))) {
            Write-Host 'stage failed: proof prove_unchanged'
            $provenMain | Out-Host
            exit 1
        }
        $lostMain = Invoke-Checked -Stage 'proof lost' -Capture -CommandLine ($Launcher + @(
            $Cmd.lost, '--repo', $OriginalDir, '--jacket', $JacketFile, $mainPages
        ))
        $lostMainText = $lostMain -join "`n"
        if (-not $lostMainText.Contains('sentences in no file')) {
            Write-Host 'stage failed: proof lost'
            $lostMain | Out-Host
            exit 1
        }
        foreach ($movedSentence in @(
            'Module state, written by the wrapper and read by the caller.',
            'Entries are never removed.',
            'The number of lookups the store has seen.',
            'A repeat asks for a key already counted.'
        )) {
            if ($lostMainText.Contains($movedSentence)) {
                Write-Host 'stage failed: proof lost'
                Write-Host "moved sentence reported lost: $movedSentence"
                $lostMain | Out-Host
                exit 1
            }
        }
        # Handing `lost` the bundle root rather than <bundle>/pages must exit 2 on stderr.
        $badLost = Invoke-SplitStreams -Stage 'proof lost bundle root refused' -Expect 2 -CommandLine ($Launcher + @(
            $Cmd.lost, '--repo', $OriginalDir, '--jacket', $JacketFile, $ProofDir
        ))
        if ($badLost.Stdout -ne '' -or -not $badLost.Stderr.Contains('<bundle>/pages rather than the proof bundle root')) {
            Write-Host 'stage failed: proof lost bundle root refused'
            Write-Host "expected empty stdout and bundle-root hint on stderr; got stdout: '$($badLost.Stdout)' stderr: $($badLost.Stderr)"
            exit 1
        }
    }
    # The partial approval, beside the main line and over the same closed
    # run (ruling #192): the author approved two of the first stage's decided
    # places, so `proof --jacket --only` sets those and nothing else. Its
    # revise holds `store.py` alone -- the only page those two places sit on
    # -- and the diff is against a page written by hand as the fixture with
    # those two places set, so a run that set a third place, or set neither,
    # fails here. A second approval names one end of the agreed move alone,
    # which is refused.
    partial = {
        Invoke-Checked -Stage 'plant-approval' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_approval; write_approval(Path(sys.argv[1]))',
            $Run
        )
        $approved = @(Get-Content -LiteralPath (Join-Path $Run 'approved.txt') | Where-Object { $_ -ne '' })
        $oneEndAddr = (Get-Content -LiteralPath (Join-Path $Run 'one-end.txt') -Raw).Trim()
        # An approved place is named with the stage that decided it.
        $only = @()
        foreach ($address in $approved) {
            $only += @('--only', "4:$address")
        }
        Invoke-Checked -Stage 'partial approval' -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $JacketFile, '--repo', $OriginalDir
        ) + $only + @('--out', $PartialDir))
        New-Item -ItemType Directory -Path $PartialExpectedDir | Out-Null
        Invoke-Checked -Stage 'partial expected' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_partial_expected; write_partial_expected(Path(sys.argv[1]))',
            $PartialExpectedDir
        )
        Invoke-Checked -Stage 'partial diff' -CommandLine @(
            'git', '-c', 'core.autocrlf=false', '--no-pager', 'diff', '--no-index', '--',
            $PartialExpectedDir, $PartialDir
        ) -OnFailure {
            Write-Host 'what the partial approval did -- the original against it:'
            & git -c core.autocrlf=false --no-pager diff --no-index -- $OriginalDir (Join-Path $PartialDir 'pages') | Out-Host
        }
        # One end of the agreed move alone. A move is approved whole or not
        # at all (Process #283), so `proof --only` refuses it, naming the
        # move, and writes nothing.
        $oneEnd = $Launcher + @(
            $Cmd.proof, '--jacket', $JacketFile, '--repo', $OriginalDir,
            '--only', "4:$oneEndAddr", '--out', $OneEndDir
        )
        $refused = Invoke-Checked -Stage 'one end refused' -Expect 1 -Capture -AndErrors -CommandLine $oneEnd
        Assert-Lines -Stage 'one end refused' -Printed $refused -CommandLine $oneEnd -Expected @(
            'copy-chief store.py@b9 -> store.py@b8: approve both ends of this move together'
        )
        Assert-NotWritten -Stage 'one end refused' -Paths @($OneEndDir)
    }
    # Production-shape `4a -> 4c(/2) -> 6` set-proof flow (Process #441 Gate 5):
    # - Stage 4a refuses in-place `f0` `patch`, moves `alpha.py@f0 -> alpha.py@b0`,
    #   pauses for `matter_approval` via `human`, and settles via `disposition`.
    # - Stage 4c (`/2` sharded) covers two-width wrap agreement, interior `b`
    #   addition, sharded turn batch dealing & joining, `diff3` (`||||||| base`),
    #   and all-withdrawn carry-forward (exit 4 -> disposition).
    # - Stage 6 settles via `collate --chief-out` (exit 0).
    # - Final `proof --jacket`, `prove_unchanged`, `lost`, checkout SHA-256
    #   invariance, and `ruff format --check` on the drafted `alpha.py`.
    set_proof = {
        New-Item -ItemType Directory -Path $SetProofRepo | Out-Null
        New-Item -ItemType Directory -Path $SetProofRun | Out-Null
        Invoke-Checked -Stage 'set_proof plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_set_proof_plant; write_set_proof_plant(Path(sys.argv[1]), Path(sys.argv[2]))',
            $SetProofRepo, $SetProofRun
        )
        Initialize-Checkout -Stage 'set_proof fixture' -Dir $SetProofRepo
        $alphaPath = Join-Path $SetProofRepo 'alpha.py'
        $betaPath = Join-Path $SetProofRepo 'beta.py'
        $initialHashes = Get-FileHashes -Dir $SetProofRepo
        Invoke-Checked -Stage 'set_proof gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $SetProofRepo, '--out', $SetProofBinder,
            $alphaPath, $betaPath
        ))
        Invoke-Checked -Stage 'set_proof topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $SetProofBinder, '--run', $SetProofRun,
            '--ref', 'HEAD', '--repo', $SetProofRepo, 'alpha.py', 'beta.py',
            '--stage', '4a=ownership-context',
            '--stage', '4c=block-context/2,function-context/2,module-context/2',
            '--stage', '6=compact', '--cap', '6=2', '--series', '6=b,c',
            '--admits', '6=patch,drop,clean,query'
        ))
        # Stage 4a: in-place f0 patch is refused (BROKEN); ownership-context moves
        # alpha.py@f0 -> alpha.py@b0, pauses with AsksMatterApproval (no "send it
        # back to"), approves via [[matter_approval]], and settles via disposition.
        Invoke-Checked -Stage 'set_proof stage open 4a' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $SetProofJacket, '--stage', '4a',
            '--repo', $SetProofRepo
        ))
        $entry4a = Get-StageEntry -Name '4a' -Jacket $SetProofJacket
        $copy4a = $entry4a.Copies[0]
        $badF0Patch = $Launcher + @(
            $Cmd.mark, '--edit-copy', $copy4a, '--address', 'alpha.py@f0',
            '--instruction', 'patch',
            '--from', '#!/usr/bin/env python3', '--to', '#!/usr/bin/env python3 -s',
            '--reason', 'isolate sys.path from user site packages',
            '--cite', 'alpha.py:1', '--repo', $SetProofRepo
        )
        $f0Refused = Invoke-Checked -Stage 'set_proof 4a f0 patch refused' -Expect 1 -Capture -CommandLine $badF0Patch
        if (-not (($f0Refused -join "`n").Contains('patch is not admitted on an f place'))) {
            Write-Host 'stage failed: set_proof 4a f0 patch refused'
            $f0Refused | Out-Host
            exit 1
        }
        $f0MoveFile = Join-Path $SetProofRun 'set-alpha-f0-move.txt'
        Invoke-Checked -Stage 'set_proof mark 4a f0 move' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $copy4a, '--address', 'alpha.py@f0',
            '--instruction', 'move', '--from', 'alpha.py@f0', '--to', 'alpha.py@b0',
            '--change', "@$f0MoveFile", '--raw-text', "@$f0MoveFile",
            '--reason', 'place interpreter line note above compute for review',
            '--cite', 'alpha.py:1', '--repo', $SetProofRepo
        ))
        foreach ($addr in @('alpha.py@a0', 'alpha.py@a1', 'alpha.py@b1', 'alpha.py@c6')) {
            Invoke-Checked -Stage "set_proof 4a clean $addr" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $copy4a, '--address', $addr,
                '--instruction', 'clean', '--cite', 'alpha.py:1', '--repo', $SetProofRepo
            ))
        }
        foreach ($addr in @('beta.py@a0', 'beta.py@b1')) {
            Invoke-Checked -Stage "set_proof 4a clean $addr" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $copy4a, '--address', $addr,
                '--instruction', 'clean', '--cite', 'beta.py:1', '--repo', $SetProofRepo
            ))
        }
        $check4aPending = Invoke-Checked -Stage 'set_proof check 4a pending approval' -Expect 5 -Capture -AndErrors -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $copy4a, '--binder', $entry4a.Received[0]
        ))
        $check4aText = $check4aPending -join "`n"
        if (-not $check4aText.Contains('asks matter approval') -or $check4aText.Contains('send it back to')) {
            Write-Host 'stage failed: set_proof check 4a pending approval'
            $check4aPending | Out-Host
            exit 1
        }
        $collate4aPending = Invoke-Checked -Stage 'set_proof collate 4a pending approval' -Expect 5 -Capture -AndErrors -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $SetProofJacket, '--stage', '4a',
            '--proof-out', $SetProof4a
        ))
        $collate4aText = $collate4aPending -join "`n"
        if (-not $collate4aText.Contains('asks matter approval') -or $collate4aText.Contains('send it back to')) {
            Write-Host 'stage failed: set_proof collate 4a pending approval'
            $collate4aPending | Out-Host
            exit 1
        }
        Assert-NotWritten -Stage 'set_proof collate 4a pending approval' -Paths @($SetProof4a)
        Invoke-Checked -Stage 'set_proof human 4a' -CommandLine ($Launcher + @(
            $Cmd.human, '--human', $SetProofHuman, '--jacket', $SetProofJacket,
            '--stage', '4a', '--at', 'alpha.py@f0', '--answer', 'approve'
        ))
        $human4aShow = Invoke-Checked -Stage 'set_proof human 4a show' -Capture -CommandLine ($Launcher + @(
            $Cmd.human, '--human', $SetProofHuman, '--jacket', $SetProofJacket,
            '--stage', '4a', '--show'
        ))
        $human4aShowText = $human4aShow -join "`n"
        if (-not $human4aShowText.Contains('matter_approval') -or $human4aShowText.Contains('(unanswered)')) {
            Write-Host 'stage failed: set_proof human 4a show'
            $human4aShow | Out-Host
            exit 1
        }
        $human4aText = Get-Content -LiteralPath $SetProofHuman -Raw
        if (-not $human4aText.Contains('approved = true')) {
            Write-Host 'stage failed: set_proof human 4a'
            Write-Host 'expected approved = true in human.toml'
            exit 1
        }
        Invoke-Checked -Stage 'set_proof check 4a' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $copy4a, '--binder', $entry4a.Received[0],
            '--human', $SetProofHuman
        ))
        Invoke-Checked -Stage 'set_proof collate 4a' -Expect 3 -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $SetProofJacket, '--stage', '4a',
            '--proof-out', $SetProof4a, '--human', $SetProofHuman
        ))
        Invoke-Checked -Stage 'set_proof disposition 4a' -CommandLine ($Launcher + @(
            $Cmd.disposition, '--proof', $SetProof4a,
            '--proof-out', $SetProof4aFinal, '--out', $SetProof4aChief,
            '--address', 'alpha.py@f0', '--to', 'alpha.py@b0',
            '--ruling', 'taken_in', '--side', 'ownership-context',
            '--reason', 'place interpreter line note above compute for review'
        ))
        Invoke-Checked -Stage 'set_proof stage close 4a' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $SetProofJacket, '--stage', '4a',
            '--chief', $SetProof4aChief
        ))
        Assert-Exists -Stage 'set_proof stage close 4a' -Path (Join-Path $SetProofRun 'proof_4a')
        Assert-Exists -Stage 'set_proof stage close 4a' -Path (Join-Path (Join-Path $SetProofRun 'proof_4a') 'pages')
        Assert-Exists -Stage 'set_proof stage close 4a imprimatur' -Path (Join-Path (Join-Path $SetProofRun 'proof_4a') 'imprimatur.json')
        Assert-Exists -Stage 'set_proof stage close 4a' -Path (Join-Path (Join-Path (Join-Path $SetProofRun 'proof_4a') 'views') 'alpha.py.diff')
        Assert-SameHashes -Stage 'set_proof after 4a close' -Dir $SetProofRepo -Expected $initialHashes
        # Stage 4c (/2 sharded across alpha.py and beta.py).
        Invoke-Checked -Stage 'set_proof stage open 4c' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $SetProofJacket, '--stage', '4c',
            '--repo', $SetProofRepo
        ))
        $entry4c = Get-StageEntry -Name '4c' -Jacket $SetProofJacket
        $root4c = $entry4c.Root
        Assert-Exists -Stage 'set_proof stage open 4c' -Path $root4c
        Assert-Exists -Stage 'set_proof stage open 4c views' -Path (Join-Path (Join-Path $SetProofRun 'views4c') 'alpha.py.diff')
        if (Test-Path -LiteralPath (Join-Path $root4c 'alpha.py.diff')) {
            Write-Host 'stage failed: set_proof stage open 4c'
            Write-Host 'unexpected view sidecar inside worktree root4c'
            exit 1
        }
        $root4cStatus = Invoke-Checked -Stage 'set_proof root4c status' -Capture -CommandLine @('git', '-C', $root4c, 'status', '--porcelain', '--untracked-files=all')
        $untracked4c = @($root4cStatus | Where-Object { $_.StartsWith('??') })
        if ($untracked4c.Count -ne 0) {
            Write-Host 'stage failed: set_proof root4c status'
            Write-Host "unexpected untracked file(s) in root4c: $($untracked4c -join '; ')"
            exit 1
        }
        $repoStatus4c = Invoke-Checked -Stage 'set_proof repo status' -Capture -CommandLine @('git', '-C', $SetProofRepo, 'status', '--porcelain')
        if (($repoStatus4c -join '').Trim() -ne '') {
            Write-Host 'stage failed: set_proof repo status'
            Write-Host "expected empty checkout status; got: $($repoStatus4c -join '; ')"
            exit 1
        }
        Assert-SameHashes -Stage 'set_proof after 4c open' -Dir $SetProofRepo -Expected $initialHashes
        if ($entry4c.Copies.Count -ne 6) {
            Write-Host 'stage failed: set_proof stage open 4c'
            Write-Host "expected 6 sharded copies (3 roles x 2), got $($entry4c.Copies.Count)"
            exit 1
        }
        $shardCopy = @{}
        $shardRecv = @{}
        for ($i = 0; $i -lt $entry4c.Copies.Count; $i++) {
            $doc = Get-Content -LiteralPath $entry4c.Copies[$i] -Raw | ConvertFrom-Json
            foreach ($sheet in $doc.sheets) {
                $shardCopy["$($doc.role)|$($sheet.path)"] = $entry4c.Copies[$i]
                $shardRecv["$($doc.role)|$($sheet.path)"] = $entry4c.Received[$i]
            }
        }
        $b1Base = Join-Path $SetProofRun 'set-alpha-b1-base.txt'
        $b1Sixty = Join-Path $SetProofRun 'set-alpha-b1-60.txt'
        $b1Eighty = Join-Path $SetProofRun 'set-alpha-b1-80.txt'
        $b5Add = Join-Path $SetProofRun 'set-alpha-b5-add.txt'
        $c4Roles = @('block-context', 'function-context', 'module-context')
        foreach ($role in $c4Roles) {
            foreach ($addr in @('alpha.py@a0', 'alpha.py@a1', 'alpha.py@b0')) {
                Invoke-Checked -Stage "set_proof 4c $role clean $addr" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $shardCopy["$role|alpha.py"], '--address', $addr,
                    '--instruction', 'clean', '--cite', 'alpha.py:1', '--repo', $root4c
                ))
            }
            Invoke-Checked -Stage "set_proof 4c $role clean beta.py@a0" -CommandLine ($Launcher + @(
                $Cmd.mark, '--edit-copy', $shardCopy["$role|beta.py"], '--address', 'beta.py@a0',
                '--instruction', 'clean', '--cite', 'beta.py:1', '--repo', $root4c
            ))
        }
        # 1. Two-width wrap agreement on alpha.py@b1 (60 cols vs 80 cols).
        Invoke-Checked -Stage 'set_proof 4c b1 block-context 60' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['block-context|alpha.py'], '--address', 'alpha.py@b1',
            '--instruction', 'correct', '--false', "@$b1Base", '--true', "@$b1Sixty",
            '--reason', 'entries are values in compute', '--cite', 'alpha.py:7', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c b1 function-context 80' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['function-context|alpha.py'], '--address', 'alpha.py@b1',
            '--instruction', 'correct', '--false', "@$b1Base", '--true', "@$b1Eighty",
            '--reason', 'entries are values in compute', '--cite', 'alpha.py:7', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c b1 module-context query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['module-context|alpha.py'], '--address', 'alpha.py@b1',
            '--instruction', 'query', '--shape', 'outside-my-role',
            '--attempted', 'read comment against compute', '--settles', 'block-context',
            '--reason', 'local guard wording is outside module remit',
            '--cite', 'alpha.py:7', '--repo', $root4c
        ))
        # 2. Interior function-body `b` addition at alpha.py@b5.
        Invoke-Checked -Stage 'set_proof 4c b5 block-context add' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['block-context|alpha.py'], '--address', 'alpha.py@b5',
            '--instruction', 'add', '--missing', 'nothing notes negative values are ignored',
            '--anchor', '`return total`', '--change', "@$b5Add",
            '--reason', 'the loop skips non-positive values before returning',
            '--cite', 'alpha.py:15', '--repo', $root4c
        ))
        # 3a. Contested place on alpha.py shard (alpha.py@c6).
        Invoke-Checked -Stage 'set_proof 4c c6 block-context' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['block-context|alpha.py'], '--address', 'alpha.py@c6',
            '--instruction', 'correct', '--false', 'unit', '--true', 'hourly',
            '--reason', 'scale multiplies by factor hourly', '--cite', 'alpha.py:18', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c c6 function-context' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['function-context|alpha.py'], '--address', 'alpha.py@c6',
            '--instruction', 'correct', '--false', 'unit', '--true', 'scalar',
            '--reason', 'factor is a scalar multiplier', '--cite', 'alpha.py:18', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c c6 module-context query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['module-context|alpha.py'], '--address', 'alpha.py@c6',
            '--instruction', 'query', '--shape', 'outside-my-role',
            '--attempted', 'read trailing comment on scale', '--settles', 'block-context',
            '--reason', 'trailing comment wording is outside module remit',
            '--cite', 'alpha.py:18', '--repo', $root4c
        ))
        # 3b. Contested place on beta.py shard (beta.py@b1) for all-withdrawn carry-forward.
        Invoke-Checked -Stage 'set_proof 4c beta b1 block-context' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['block-context|beta.py'], '--address', 'beta.py@b1',
            '--instruction', 'correct', '--false', 'Cap value at limit.', '--true', 'Bound value above by limit.',
            '--reason', 'min bounds value from above', '--cite', 'beta.py:6', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c beta b1 function-context' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['function-context|beta.py'], '--address', 'beta.py@b1',
            '--instruction', 'correct', '--false', 'Cap value at limit.', '--true', 'Keep value at or below limit.',
            '--reason', 'describe the upper bound returned by min', '--cite', 'beta.py:6', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof 4c beta b1 module-context query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $shardCopy['module-context|beta.py'], '--address', 'beta.py@b1',
            '--instruction', 'query', '--shape', 'outside-my-role',
            '--attempted', 'read comment on clamp', '--settles', 'block-context',
            '--reason', 'local clamp wording is outside module remit',
            '--cite', 'beta.py:5', '--repo', $root4c
        ))
        for ($i = 0; $i -lt $entry4c.Copies.Count; $i++) {
            Invoke-Checked -Stage "set_proof check 4c copy $i" -CommandLine ($Launcher + @(
                $Cmd.check, '--edit-copy', $entry4c.Copies[$i], '--binder', $entry4c.Received[$i]
            ))
        }
        $collate4cOut = Invoke-Checked -Stage 'set_proof collate 4c' -Expect 4 -Capture -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $SetProofJacket, '--stage', '4c',
            '--proof-out', $SetProof4c, '--batch-out', $SetProof4cBatch
        ))
        # Pre-close proof_4c/{pages,views} (including multi-role .diff3) must exist before `stage close 4c`.
        Assert-Exists -Stage 'set_proof pre-close proof_4c pages' -Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'pages')
        Assert-Exists -Stage 'set_proof pre-close proof_4c views' -Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'views')
        $alphaDiff34c = Join-Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'views') 'alpha.py.diff3'
        Assert-Exists -Stage 'set_proof pre-close proof_4c alpha.py.diff3' -Path $alphaDiff34c
        $alphaDiff3Text = Get-Content -LiteralPath $alphaDiff34c -Raw
        Assert-ContainsAll -Stage 'set_proof pre-close proof_4c alpha.py.diff3' -Text $alphaDiff3Text -Needles @(
            '<<<<<<< conflict', '||||||| base', '======= block-context', '======= function-context'
        ) -Context $alphaDiff34c
        $b1Line = @($collate4cOut | Where-Object { $_.Contains('alpha.py@b1') })
        if (-not (($b1Line -join "`n").Contains('decided alpha.py@b1:'))) {
            Write-Host 'stage failed: set_proof collate 4c'
            Write-Host 'expected alpha.py@b1 wrap-equivalent proposals to settle as decided; collate printed:'
            $collate4cOut | Out-Host
            exit 1
        }
        # Locate emitted per-shard batches for block-context, function-context, and module-context.
        $bcShards = @()
        $fcShards = @()
        $mcShards = @()
        foreach ($idx in 1..2) {
            $pBc = Join-Path $SetProofRun "batch4c_block-context_$idx.json"
            $pFc = Join-Path $SetProofRun "batch4c_function-context_$idx.json"
            $pMc = Join-Path $SetProofRun "batch4c_module-context_$idx.json"
            if (Test-Path -LiteralPath $pBc) { $bcShards += $pBc }
            if (Test-Path -LiteralPath $pFc) { $fcShards += $pFc }
            if (Test-Path -LiteralPath $pMc) { $mcShards += $pMc }
        }
        if ($bcShards.Count -ne 2 -or $fcShards.Count -ne 2) {
            Write-Host 'stage failed: set_proof shard batches'
            Write-Host "expected 2 shards each for block-context and function-context; got $($bcShards.Count) and $($fcShards.Count)"
            exit 1
        }
        $bcAlphaShard = ''
        $bcBetaShard = ''
        foreach ($shard in $bcShards) {
            $addrs = @((Get-Content -LiteralPath $shard -Raw | ConvertFrom-Json).'block-context' | ForEach-Object { $_.address })
            if ($addrs -contains 'alpha.py@c6') { $bcAlphaShard = $shard }
            if ($addrs -contains 'beta.py@b1') { $bcBetaShard = $shard }
        }
        $fcAlphaShard = ''
        $fcBetaShard = ''
        foreach ($shard in $fcShards) {
            $addrs = @((Get-Content -LiteralPath $shard -Raw | ConvertFrom-Json).'function-context' | ForEach-Object { $_.address })
            if ($addrs -contains 'alpha.py@c6') { $fcAlphaShard = $shard }
            if ($addrs -contains 'beta.py@b1') { $fcBetaShard = $shard }
        }
        $mcAlphaShard = $mcShards[0]
        $diff3Shown = Invoke-Checked -Stage 'set_proof diff_mark show alpha.py@c6' -Capture -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $bcAlphaShard, '--role', 'block-context',
            '--address', 'alpha.py@c6', '--show'
        ))
        if (-not (($diff3Shown -join "`n").Contains('||||||| base'))) {
            Write-Host 'stage failed: set_proof diff_mark show alpha.py@c6'
            Write-Host 'expected ||||||| base marker in output:'
            $diff3Shown | Out-Host
            exit 1
        }
        $ansBcAlpha = Join-Path $SetProofRun 'ans4c-bc-alpha.json'
        $ansBcBeta = Join-Path $SetProofRun 'ans4c-bc-beta.json'
        $ansFcAlpha = Join-Path $SetProofRun 'ans4c-fc-alpha.json'
        $ansFcBeta = Join-Path $SetProofRun 'ans4c-fc-beta.json'
        $ansMcAlpha = Join-Path $SetProofRun 'ans4c-mc-alpha.json'
        Invoke-Checked -Stage 'set_proof ans bc c6 agree' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $bcAlphaShard, '--answers', $ansBcAlpha,
            '--role', 'block-context', '--address', 'alpha.py@c6',
            '--instruction', 'agree', '--side', 'function-context',
            '--reason', 'scalar unit scaling matches the signature'
        ))
        Invoke-Checked -Stage 'set_proof ans fc c6 hold' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $fcAlphaShard, '--answers', $ansFcAlpha,
            '--role', 'function-context', '--address', 'alpha.py@c6',
            '--instruction', 'hold', '--reason', 'factor is a scalar multiplier'
        ))
        Invoke-Checked -Stage 'set_proof ans fc b5 clean' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $fcAlphaShard, '--answers', $ansFcAlpha,
            '--role', 'function-context', '--address', 'alpha.py@b5',
            '--instruction', 'clean', '--reason', 'matches the loop condition',
            '--cite', 'alpha.py:13', '--repo', $root4c
        ))
        Invoke-Checked -Stage 'set_proof ans mc b5 clean' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $mcAlphaShard, '--answers', $ansMcAlpha,
            '--role', 'module-context', '--address', 'alpha.py@b5',
            '--instruction', 'clean', '--reason', 'matches the loop condition',
            '--cite', 'alpha.py:13', '--repo', $root4c
        ))
        # Both proposing roles withdraw on beta.py@b1 -> must carry forward (exit 4).
        Invoke-Checked -Stage 'set_proof ans bc beta withdraw' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $bcBetaShard, '--answers', $ansBcBeta,
            '--role', 'block-context', '--address', 'beta.py@b1',
            '--instruction', 'withdraw', '--reason', 'withdrawing to test carry-forward'
        ))
        Invoke-Checked -Stage 'set_proof ans fc beta withdraw' -CommandLine ($Launcher + @(
            $Cmd.diff_mark, '--sent', $fcBetaShard, '--answers', $ansFcBeta,
            '--role', 'function-context', '--address', 'beta.py@b1',
            '--instruction', 'withdraw', '--reason', 'withdrawing to test carry-forward'
        ))
        # Turn-time human --show with --from-proof holding an f0 approval must not re-surface it.
        $turnIsoOut = Invoke-Checked -Stage 'set_proof turn human isolation' -Capture -CommandLine ($Launcher + @(
            $Cmd.human, '--sent', $bcAlphaShard,
            '--from-answers', "block-context=$ansBcAlpha",
            '--from-proof', $SetProof4a, '--show'
        ))
        if (($turnIsoOut -join "`n").Contains('alpha.py@f0')) {
            Write-Host 'stage failed: set_proof turn human isolation'
            Write-Host 'TurnAnswersSource re-surfaced mark-stage f0 approval:'
            $turnIsoOut | Out-Host
            exit 1
        }
        $turn4cOut = Invoke-Checked -Stage 'set_proof turn 4c joined' -Expect 4 -Capture -CommandLine ($Launcher + @(
            $Cmd.turn, '--proof', $SetProof4c,
            '--answers', "block-context=$ansBcAlpha",
            '--answers', "block-context=$ansBcBeta",
            '--answers', "function-context=$ansFcAlpha",
            '--answers', "function-context=$ansFcBeta",
            '--answers', "module-context=$ansMcAlpha",
            '--proof-out', $SetProof4cTurn1, '--batch-out', $SetProof4cBatch2
        ))
        $betaLine = @($turn4cOut | Where-Object { $_.Contains('beta.py@b1') })
        if (-not (($betaLine -join "`n").Contains('escalation'))) {
            Write-Host 'stage failed: set_proof turn 4c joined'
            Write-Host 'expected all-withdrawn beta.py@b1 to remain escalated; turn printed:'
            $turn4cOut | Out-Host
            exit 1
        }
        Invoke-Checked -Stage 'set_proof disposition 4c' -CommandLine ($Launcher + @(
            $Cmd.disposition, '--proof', $SetProof4cTurn1,
            '--proof-out', $SetProof4cFinal, '--out', $SetProof4cChief,
            '--address', 'beta.py@b1', '--ruling', 'taken_in', '--side', 'block-context',
            '--reason', 'retain upper-bound wording after both sides withdrew'
        ))
        Invoke-Checked -Stage 'set_proof stage close 4c' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $SetProofJacket, '--stage', '4c',
            '--chief', $SetProof4cChief
        ))
        Assert-Exists -Stage 'set_proof stage close 4c' -Path (Join-Path $SetProofRun 'proof_4c')
        Assert-Exists -Stage 'set_proof stage close 4c imprimatur' -Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'imprimatur.json')
        $alphaDiff4c = Join-Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'views') 'alpha.py.diff'
        Assert-Exists -Stage 'set_proof stage close 4c' -Path $alphaDiff4c
        $alphaDiffText = Get-Content -LiteralPath $alphaDiff4c -Raw
        foreach ($expectedDiffLine in @(
            '#!/usr/bin/env python3',
            '# Negative values are ignored here.',
            '# scalar scaling'
        )) {
            if (-not $alphaDiffText.Contains($expectedDiffLine)) {
                Write-Host 'stage failed: set_proof stage close 4c'
                Write-Host "expected cumulative diff proof_4c/views/alpha.py.diff to contain '$expectedDiffLine'"
                exit 1
            }
        }
        Assert-Exists -Stage 'set_proof stage close 4c' -Path (Join-Path (Join-Path (Join-Path $SetProofRun 'proof_4c') 'views') 'beta.py.diff')
        # Stage 6: open, mark dealt places clean, auto-close via collate --chief-out.
        Invoke-Checked -Stage 'set_proof stage open 6' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $SetProofJacket, '--stage', '6',
            '--repo', $SetProofRepo
        ))
        $entry6 = Get-StageEntry -Name '6' -Jacket $SetProofJacket
        Assert-Exists -Stage 'set_proof stage open 6' -Path $entry6.Root
        $copy6 = $entry6.Copies[0]
        $doc6 = Get-Content -LiteralPath $copy6 -Raw | ConvertFrom-Json
        $marked6 = 0
        foreach ($sheet in $doc6.sheets) {
            foreach ($slot in $sheet.marks) {
                Invoke-Checked -Stage "set_proof 6 clean $($slot.address)" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $copy6, '--address', $slot.address,
                    '--instruction', 'clean', '--reason', 'each line states a distinct constraint',
                    '--cite', "$($sheet.path):1", '--repo', $entry6.Root
                ))
                $marked6++
            }
        }
        if ($marked6 -le 0) {
            Write-Host 'stage failed: set_proof stage open 6'
            Write-Host 'expected stage 6 to deal at least one place, got 0'
            exit 1
        }
        Invoke-Checked -Stage 'set_proof check 6' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $copy6, '--binder', $entry6.Received[0]
        ))
        Invoke-Checked -Stage 'set_proof collate 6' -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $SetProofJacket, '--stage', '6',
            '--proof-out', $SetProof6, '--chief-out', $SetProof6Chief
        ))
        Invoke-Checked -Stage 'set_proof stage close 6' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $SetProofJacket, '--stage', '6',
            '--chief', $SetProof6Chief
        ))
        Assert-Exists -Stage 'set_proof stage close 6' -Path (Join-Path $SetProofRun 'proof_6')
        Assert-Exists -Stage 'set_proof stage close 6 pages' -Path (Join-Path (Join-Path $SetProofRun 'proof_6') 'pages')
        Assert-Exists -Stage 'set_proof stage close 6 views' -Path (Join-Path (Join-Path $SetProofRun 'proof_6') 'views')
        Assert-Exists -Stage 'set_proof stage close 6 imprimatur' -Path (Join-Path (Join-Path $SetProofRun 'proof_6') 'imprimatur.json')
        # Closed stage entries in jacket.json record closed.chief and never closed.proof.
        $closedJacket = Get-Content -LiteralPath $SetProofJacket -Raw | ConvertFrom-Json
        foreach ($stageKey in @('4a', '4c', '6')) {
            $closedProps = @($closedJacket.stages.$stageKey.closed.PSObject.Properties.Name)
            if ($closedProps -notcontains 'chief' -or $closedProps -contains 'proof') {
                Write-Host 'stage failed: set_proof closed jacket schema'
                Write-Host "stage $stageKey closed keys expected chief and no proof; got: $($closedProps -join ', ')"
                exit 1
            }
        }
        # Final replay, prove_unchanged, lost, checkout invariance, ruff format --check.
        Invoke-Checked -Stage 'set_proof proof' -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $SetProofJacket, '--repo', $SetProofRepo,
            '--out', $SetProofOut
        ))
        $setProofPages = Join-Path $SetProofOut 'pages'
        Invoke-Checked -Stage 'set_proof prove_unchanged' -CommandLine ($Launcher + @(
            $Cmd.prove_unchanged, '--drafts', $setProofPages, '--repo', $SetProofRepo,
            '--imprimatur', (Join-Path $SetProofOut 'imprimatur.json'),
            'alpha.py', 'beta.py'
        ))
        Invoke-Checked -Stage 'set_proof lost' -CommandLine ($Launcher + @(
            $Cmd.lost, '--repo', $SetProofRepo, '--jacket', $SetProofJacket,
            $setProofPages
        ))
        Assert-SameHashes -Stage 'set_proof final repo unchanged' -Dir $SetProofRepo -Expected $initialHashes
        Invoke-Checked -Stage 'set_proof ruff format check alpha.py' -CommandLine @(
            'uv', 'run', 'ruff', 'format', '--check', (Join-Path $setProofPages 'alpha.py')
        )
    }
    multi_concern = {
        New-Item -ItemType Directory -Path $MultiConcernRepo | Out-Null
        New-Item -ItemType Directory -Path $MultiConcernRun | Out-Null
        Invoke-Checked -Stage 'multi_concern plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_multi_concern_plant; write_multi_concern_plant(Path(sys.argv[1]))',
            $MultiConcernRepo
        )
        Initialize-Checkout -Stage 'multi_concern fixture' -Dir $MultiConcernRepo
        $concernPath = Join-Path $MultiConcernRepo 'concern.py'
        Invoke-Checked -Stage 'multi_concern gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $MultiConcernRepo, '--out', $MultiConcernBinder,
            $concernPath
        ))
        Invoke-Checked -Stage 'multi_concern topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $MultiConcernBinder, '--run', $MultiConcernRun,
            '--ref', 'HEAD', '--repo', $MultiConcernRepo, 'concern.py',
            '--stage', '4=block-context,function-context'
        ))
        Invoke-Checked -Stage 'multi_concern open' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $MultiConcernJacket, '--stage', '4',
            '--repo', $MultiConcernRepo
        ))
        $mcEntry = Get-StageEntry -Name '4' -Jacket $MultiConcernJacket
        $mcCopy = @{}
        $mcRecv = @{}
        for ($i = 0; $i -lt $mcEntry.Copies.Count; $i++) {
            $mcRole = (Get-Content -LiteralPath $mcEntry.Copies[$i] -Raw | ConvertFrom-Json).role
            $mcCopy[$mcRole] = $mcEntry.Copies[$i]
            $mcRecv[$mcRole] = $mcEntry.Received[$i]
        }
        Invoke-Checked -Stage 'multi_concern block query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $mcCopy['block-context'], '--address', 'concern.py@b1',
            '--instruction', 'query', '--shape', 'human-review-necessary',
            '--attempted', 'read cache comment against fetch', '--settles', 'code concern',
            '--reason', 'fetch holds an unbounded cache',
            '--cite', 'concern.py:2', '--repo', $MultiConcernRepo
        ))
        Invoke-Checked -Stage 'multi_concern function query' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $mcCopy['function-context'], '--address', 'concern.py@b1',
            '--instruction', 'query', '--shape', 'human-review-necessary',
            '--attempted', 'read fetch signature against comment', '--settles', 'code concern',
            '--reason', 'fetch exposes no cache eviction',
            '--cite', 'concern.py:1', '--repo', $MultiConcernRepo
        ))
        Invoke-Checked -Stage 'multi_concern human record' -CommandLine ($Launcher + @(
            $Cmd.human, '--human', $MultiConcernHuman, '--jacket', $MultiConcernJacket,
            '--stage', '4', '--at', 'concern.py@b1', '--answer', 'add a TODO'
        ))
        $mcShowInit = Invoke-Checked -Stage 'multi_concern human show recorded' -Capture -CommandLine ($Launcher + @(
            $Cmd.human, '--human', $MultiConcernHuman, '--jacket', $MultiConcernJacket,
            '--stage', '4', '--show'
        ))
        $mcShowInitText = $mcShowInit -join "`n"
        if (-not $mcShowInitText.Contains('code_concern') -or $mcShowInitText.Contains('(unanswered)')) {
            Write-Host 'stage failed: multi_concern human show recorded'
            $mcShowInit | Out-Host
            exit 1
        }
        $mcLedger = Get-Content -LiteralPath $MultiConcernHuman -Raw
        foreach ($needle in @('code_concern', 'block-context', 'function-context')) {
            if (-not $mcLedger.Contains($needle)) {
                Write-Host 'stage failed: multi_concern human record'
                Write-Host "expected '$needle' in human.toml"
                exit 1
            }
        }
        # Withdraw one sibling query and verify the remaining role's concern stays answered.
        Invoke-Checked -Stage 'multi_concern withdraw sibling' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $mcCopy['function-context'], '--address', 'concern.py@b1',
            '--withdraw', '--instruction', 'query'
        ))
        Invoke-Checked -Stage 'multi_concern sibling clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $mcCopy['function-context'], '--address', 'concern.py@b1',
            '--instruction', 'clean', '--cite', 'concern.py:1', '--repo', $MultiConcernRepo
        ))
        $mcCheck = Invoke-Checked -Stage 'multi_concern check remaining' -Expect 5 -Capture -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $mcCopy['block-context'], '--binder', $mcRecv['block-context'],
            '--human', $MultiConcernHuman
        ))
        if (-not (($mcCheck -join "`n").Contains('answered by the human concern.py@b1: block-context -- add a TODO'))) {
            Write-Host 'stage failed: multi_concern check remaining'
            $mcCheck | Out-Host
            exit 1
        }
        $mcShow = Invoke-Checked -Stage 'multi_concern human show' -Capture -CommandLine ($Launcher + @(
            $Cmd.human, '--jacket', $MultiConcernJacket, '--stage', '4',
            '--human', $MultiConcernHuman, '--show'
        ))
        if (($mcShow -join "`n").Contains('(unanswered)')) {
            Write-Host 'stage failed: multi_concern human show'
            $mcShow | Out-Host
            exit 1
        }
    }
    freeform = {
        New-Item -ItemType Directory -Path $FreeformRepo | Out-Null
        New-Item -ItemType Directory -Path $FreeformRun | Out-Null
        Invoke-Checked -Stage 'freeform plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_freeform_plant; write_freeform_plant(Path(sys.argv[1]), Path(sys.argv[2]))',
            $FreeformRepo, $Run
        )
        Initialize-Checkout -Stage 'freeform fixture' -Dir $FreeformRepo
        $helperPath = Join-Path $FreeformRepo 'helper.py'
        $guidePath = Join-Path $FreeformRepo 'guide.js'
        $guideDraftSource = Join-Path $Run 'freeform-guide-draft.txt'
        Invoke-Checked -Stage 'freeform gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $FreeformRepo, '--out', $FreeformBinder,
            $helperPath, $guidePath
        ))
        Invoke-Checked -Stage 'freeform topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $FreeformBinder, '--run', $FreeformRun,
            '--ref', 'HEAD', '--repo', $FreeformRepo, 'helper.py', 'guide.js',
            '--stage', '4=ownership-context', '--stage', '5=block-context'
        ))
        Invoke-Checked -Stage 'freeform open 4' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $FreeformJacket, '--stage', '4',
            '--repo', $FreeformRepo
        ))
        $ffEntry4 = Get-StageEntry -Name '4' -Jacket $FreeformJacket
        $ffCopy4 = $ffEntry4.Copies[0]
        $ffFindings4 = Join-Path (Join-Path (Join-Path $FreeformRun 'freeform') ([System.IO.Path]::GetFileNameWithoutExtension($ffCopy4))) 'findings.json'
        $ffDecided4 = Join-Path (Join-Path $FreeformRun 'freeform') 'decided_4.json'
        $ffDraftDir = Join-Path (Join-Path $FreeformRun 'freeform') 'draft'
        $ffDraftGuide = Join-Path $ffDraftDir 'guide.js'
        Invoke-Checked -Stage 'freeform sweep' -CommandLine ($Launcher + @(
            $Cmd.freeform, 'sweep', '--findings', $ffFindings4,
            '--binder', $ffEntry4.Received[0], '--copy', $ffCopy4,
            '--repo', $FreeformRepo, '--file', 'guide.js', '--swept', '1,2'
        ))
        Invoke-Checked -Stage 'freeform mark' -CommandLine ($Launcher + @(
            $Cmd.freeform, 'mark', '--findings', $ffFindings4,
            '--binder', $ffEntry4.Received[0], '--copy', $ffCopy4,
            '--repo', $FreeformRepo, '--at', 'guide.js:2',
            '--instruction', 'correct', '--reason', 'config must be checked before running',
            '--cite', 'guide.js:2'
        ))
        New-Item -ItemType Directory -Path $ffDraftDir -Force | Out-Null
        Copy-Item -LiteralPath $guideDraftSource -Destination $ffDraftGuide
        Invoke-Checked -Stage 'freeform decide' -CommandLine ($Launcher + @(
            $Cmd.freeform, 'decide', '--decided', $ffDecided4,
            '--jacket', $FreeformJacket, '--stage', '4',
            '--repo', $FreeformRepo, '--at', 'guide.js:2',
            '--instruction', 'correct', '--roles', 'ownership-context',
            '--reason', 'config must be checked before running',
            '--cite', 'guide.js:2'
        ))
        Invoke-Checked -Stage 'freeform mark helper clean' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $ffCopy4, '--address', 'helper.py@b1',
            '--instruction', 'clean', '--cite', 'helper.py:1', '--repo', $FreeformRepo
        ))
        Invoke-Checked -Stage 'freeform check 4' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $ffCopy4, '--binder', $ffEntry4.Received[0]
        ))
        Invoke-Checked -Stage 'freeform collate 4' -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $FreeformJacket, '--stage', '4',
            '--proof-out', (Join-Path $FreeformRun 'proof4.json'),
            '--chief-out', $FreeformChief4
        ))
        Invoke-Checked -Stage 'freeform close 4' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $FreeformJacket, '--stage', '4',
            '--chief', $FreeformChief4
        ))
        Invoke-Checked -Stage 'freeform open 5' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $FreeformJacket, '--stage', '5',
            '--repo', $FreeformRepo
        ))
        $ffRoot5 = (Get-StageEntry -Name '5' -Jacket $FreeformJacket).Root
        Assert-Exists -Stage 'freeform open 5' -Path $ffRoot5
        # stage reopen rolls back freeform/draft/ and downstream stage 5.
        Invoke-Checked -Stage 'freeform reopen 4' -CommandLine ($Launcher + @(
            $Cmd.stage, 'reopen', '--jacket', $FreeformJacket, '--stage', '4',
            '--repo', $FreeformRepo
        ))
        Assert-NotWritten -Stage 'freeform reopen 4' -Paths @($ffRoot5, $ffDraftGuide, $ffDecided4)
        # Re-close stage 4, open stage 5, then exercise `stage cleanup --jacket`.
        $ffEntry4b = Get-StageEntry -Name '4' -Jacket $FreeformJacket
        $ffCopy4b = $ffEntry4b.Copies[0]
        New-Item -ItemType Directory -Path $ffDraftDir -Force | Out-Null
        Copy-Item -LiteralPath $guideDraftSource -Destination $ffDraftGuide
        Invoke-Checked -Stage 'freeform decide again' -CommandLine ($Launcher + @(
            $Cmd.freeform, 'decide', '--decided', $ffDecided4,
            '--jacket', $FreeformJacket, '--stage', '4',
            '--repo', $FreeformRepo, '--at', 'guide.js:2',
            '--instruction', 'correct', '--roles', 'ownership-context',
            '--reason', 'config must be checked before running',
            '--cite', 'guide.js:2'
        ))
        Invoke-Checked -Stage 'freeform mark helper clean again' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $ffCopy4b, '--address', 'helper.py@b1',
            '--instruction', 'clean', '--cite', 'helper.py:1', '--repo', $FreeformRepo
        ))
        Invoke-Checked -Stage 'freeform collate 4 again' -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $FreeformJacket, '--stage', '4',
            '--proof-out', (Join-Path $FreeformRun 'proof4b.json'),
            '--chief-out', $FreeformChief4
        ))
        Invoke-Checked -Stage 'freeform close 4 again' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $FreeformJacket, '--stage', '4',
            '--chief', $FreeformChief4
        ))
        Invoke-Checked -Stage 'freeform open 5 again' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $FreeformJacket, '--stage', '5',
            '--repo', $FreeformRepo
        ))
        $ffRoot5b = (Get-StageEntry -Name '5' -Jacket $FreeformJacket).Root
        Assert-Exists -Stage 'freeform open 5 again' -Path $ffRoot5b
        Invoke-Checked -Stage 'freeform cleanup' -CommandLine ($Launcher + @(
            $Cmd.stage, 'cleanup', '--jacket', $FreeformJacket, '--repo', $FreeformRepo
        ))
        $leftoverRoots = @(Get-ChildItem -LiteralPath $FreeformRun -Directory -Filter 'root*')
        if ($leftoverRoots.Count -ne 0) {
            Write-Host 'stage failed: freeform cleanup'
            Write-Host "remaining root* dirs: $($leftoverRoots.Name -join ', ')"
            exit 1
        }
        # Freeform-only prove_unchanged returns UNCHECKED and exits 0.
        New-Item -ItemType Directory -Path $FreeformDraftOnlyDir | Out-Null
        Copy-Item -LiteralPath $guideDraftSource -Destination (Join-Path $FreeformDraftOnlyDir 'guide.js')
        $ffProve = Invoke-Checked -Stage 'freeform prove_unchanged' -Capture -CommandLine ($Launcher + @(
            $Cmd.prove_unchanged, '--drafts', $FreeformDraftOnlyDir, '--repo', $FreeformRepo,
            'guide.js'
        ))
        if (-not (($ffProve -join "`n").Contains('UNCHECKED (no reader)'))) {
            Write-Host 'stage failed: freeform prove_unchanged'
            $ffProve | Out-Host
            exit 1
        }
    }
    cross_stage = {
        New-Item -ItemType Directory -Path $CrossRepo | Out-Null
        New-Item -ItemType Directory -Path $CrossRun | Out-Null
        Invoke-Checked -Stage 'cross_stage plant' -CommandLine @(
            'uv', 'run', 'python', '-c',
            'import sys; sys.path.insert(0, "scripts"); from pathlib import Path; from smoke_fixture import write_cross_stage_plant; write_cross_stage_plant(Path(sys.argv[1]), Path(sys.argv[2]))',
            $CrossRepo, $CrossRun
        )
        Initialize-Checkout -Stage 'cross_stage fixture' -Dir $CrossRepo
        $crossHashes = Get-FileHashes -Dir $CrossRepo
        $crossAPath = Join-Path $CrossRepo 'cross_a.py'
        $b1MoveTxt = Join-Path $CrossRun 'cross-b1-move.txt'
        $b2MoveTxt = Join-Path $CrossRun 'cross-b2-move.txt'
        $a1DocTxt = Join-Path $CrossRun 'cross-a1-doc.txt'
        $b1AddTxt = Join-Path $CrossRun 'cross-b1-add.txt'
        $crossProof4a = Join-Path $Run 'cross-4a-proof0.json'
        $crossChief4a = Join-Path $CrossRun '4a_chief.json'
        $crossProof4c = Join-Path $Run 'cross-4c-proof0.json'
        $crossBatch4c = Join-Path $CrossRun '4c_batch1.json'
        $crossTurn1Proof4c = Join-Path $Run 'cross-4c-proof1.json'
        $crossChief4c = Join-Path $CrossRun '4c_chief.json'
        Invoke-Checked -Stage 'cross_stage gather' -CommandLine ($Launcher + @(
            $Cmd.gather, '--repo', $CrossRepo, '--out', $CrossBinder,
            $crossAPath
        ))
        Invoke-Checked -Stage 'cross_stage topology' -CommandLine ($Launcher + @(
            $Cmd.topology, '--build', '--binder', $CrossBinder, '--run', $CrossRun,
            '--ref', 'HEAD', '--repo', $CrossRepo, 'cross_a.py',
            '--stage', '4a=ownership-context',
            '--stage', '4c=block-context,function-context,module-context'
        ))
        # Stage 4a: auto-decided whole-paragraph move to unscoped cross_b.py@b0
        # and partial-gap move out of cross_a.py@b2 onto undocumented cross_a.py@a1.
        Invoke-Checked -Stage 'cross_stage open 4a' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $CrossJacket, '--stage', '4a',
            '--repo', $CrossRepo
        ))
        $csEntry4a = Get-StageEntry -Name '4a' -Jacket $CrossJacket
        $csCopy4a = $csEntry4a.Copies[0]
        Invoke-Checked -Stage 'cross_stage 4a move b1 to unscoped cross_b' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4a, '--address', 'cross_a.py@b1',
            '--instruction', 'move', '--from', 'cross_a.py@b1', '--to', 'cross_b.py@b0',
            '--change', "@$b1MoveTxt", '--raw-text', "@$b1MoveTxt",
            '--reason', 'note describes z in cross_b',
            '--cite', 'cross_b.py:1', '--repo', $CrossRepo
        ))
        Invoke-Checked -Stage 'cross_stage 4a partial move b2 to a1' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4a, '--address', 'cross_a.py@b2',
            '--instruction', 'move', '--from', 'Movable second.', '--to', 'cross_a.py@a1',
            '--change', "@$b2MoveTxt", '--raw-text', "@$a1DocTxt",
            '--reason', 'second paragraph documents target',
            '--cite', 'cross_a.py:7', '--repo', $CrossRepo
        ))
        Invoke-Checked -Stage 'cross_stage check 4a' -CommandLine ($Launcher + @(
            $Cmd.check, '--edit-copy', $csCopy4a, '--binder', $csEntry4a.Received[0]
        ))
        Invoke-Checked -Stage 'cross_stage collate 4a auto-decided' -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $CrossJacket, '--stage', '4a',
            '--proof-out', $crossProof4a, '--chief-out', $crossChief4a
        ))
        Assert-Exists -Stage 'cross_stage collate 4a chief' -Path $crossChief4a
        Invoke-Checked -Stage 'cross_stage close 4a' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $CrossJacket, '--stage', '4a',
            '--chief', $crossChief4a
        ))
        # Stage 4c: unscoped cross_b.py joins binder4c.json, vacated cross_a.py@b1
        # stays addressable, and cross-stage edits raise stage 4a advisory notes.
        Invoke-Checked -Stage 'cross_stage open 4c' -CommandLine ($Launcher + @(
            $Cmd.stage, 'open', '--jacket', $CrossJacket, '--stage', '4c',
            '--repo', $CrossRepo
        ))
        $csEntry4c = Get-StageEntry -Name '4c' -Jacket $CrossJacket
        $crossRoot4c = $csEntry4c.Root
        $csBinder4cPages = @((Get-Content -LiteralPath $csEntry4c.Binder -Raw | ConvertFrom-Json).pages | ForEach-Object { $_.path })
        if ($csBinder4cPages -notcontains 'cross_b.py') {
            Write-Host 'stage failed: cross_stage open 4c'
            Write-Host "expected cross_b.py in binder4c.json; got: $($csBinder4cPages -join ', ')"
            exit 1
        }
        $csFindOut = Invoke-Checked -Stage 'cross_stage addresses find vacated b1' -Capture -CommandLine ($Launcher + @(
            $Cmd.addresses, 'find', '--file', 'cross_a.py', '--repo', $crossRoot4c,
            '--line', '2', '--series', 'b'
        ))
        Assert-ContainsAll -Stage 'cross_stage addresses find vacated b1' -Text ($csFindOut -join "`n") -Needles @('cross_a.py@b1')
        $csCopy4c = @{}
        $csRecv4c = @{}
        for ($i = 0; $i -lt $csEntry4c.Copies.Count; $i++) {
            $csRole = (Get-Content -LiteralPath $csEntry4c.Copies[$i] -Raw | ConvertFrom-Json).role
            $csCopy4c[$csRole] = $csEntry4c.Copies[$i]
            $csRecv4c[$csRole] = $csEntry4c.Received[$i]
        }
        Invoke-Checked -Stage 'cross_stage 4c bc add vacated b1' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4c['block-context'], '--address', 'cross_a.py@b1',
            '--instruction', 'add', '--missing', 'note on x reassignment',
            '--anchor', '`x = 1`', '--change', "@$b1AddTxt",
            '--reason', 'state x reassignment at b1',
            '--cite', 'cross_a.py:2', '--repo', $crossRoot4c
        ))
        Invoke-Checked -Stage 'cross_stage 4c bc correct remaining b2' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4c['block-context'], '--address', 'cross_a.py@b2',
            '--instruction', 'correct', '--false', 'Kept first.', '--true', 'Kept first updated.',
            '--reason', 'update remaining gap paragraph',
            '--cite', 'cross_a.py:4', '--repo', $crossRoot4c
        ))
        Invoke-Checked -Stage 'cross_stage 4c bc patch arrived a1' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4c['block-context'], '--address', 'cross_a.py@a1',
            '--instruction', 'patch', '--from', 'Movable second.', '--to', 'Return x from target.',
            '--reason', 'describe target return value',
            '--cite', 'cross_a.py:6', '--repo', $crossRoot4c
        ))
        Invoke-Checked -Stage 'cross_stage 4c bc clean cross_b b0' -CommandLine ($Launcher + @(
            $Cmd.mark, '--edit-copy', $csCopy4c['block-context'], '--address', 'cross_b.py@b0',
            '--instruction', 'clean', '--cite', 'cross_b.py:3', '--repo', $crossRoot4c
        ))
        foreach ($peer in @('function-context', 'module-context')) {
            foreach ($spec in @(
                @('cross_a.py@b2', 'cross_a.py:4'),
                @('cross_a.py@a1', 'cross_a.py:6'),
                @('cross_b.py@b0', 'cross_b.py:3')
            )) {
                Invoke-Checked -Stage "cross_stage 4c $peer clean $($spec[0])" -CommandLine ($Launcher + @(
                    $Cmd.mark, '--edit-copy', $csCopy4c[$peer], '--address', $spec[0],
                    '--instruction', 'clean', '--cite', $spec[1], '--repo', $crossRoot4c
                ))
            }
        }
        foreach ($role in @('block-context', 'function-context', 'module-context')) {
            Invoke-Checked -Stage "cross_stage check 4c $role" -CommandLine ($Launcher + @(
                $Cmd.check, '--edit-copy', $csCopy4c[$role], '--binder', $csRecv4c[$role]
            ))
        }
        Invoke-Checked -Stage 'cross_stage collate 4c' -Expect 3 -CommandLine ($Launcher + @(
            $Cmd.collate, '--jacket', $CrossJacket, '--stage', '4c',
            '--proof-out', $crossProof4c, '--batch-out', $crossBatch4c
        ))
        $csAns = @{
            'function-context' = Join-Path $CrossRun '4c_ans_fc.json'
            'module-context' = Join-Path $CrossRun '4c_ans_mc.json'
        }
        foreach ($peer in @('function-context', 'module-context')) {
            foreach ($addr in @('cross_a.py@b1', 'cross_a.py@b2', 'cross_a.py@a1')) {
                Invoke-Checked -Stage "cross_stage diff_mark $peer $addr" -CommandLine ($Launcher + @(
                    $Cmd.diff_mark, '--sent', $crossBatch4c, '--answers', $csAns[$peer],
                    '--role', $peer, '--address', $addr,
                    '--instruction', 'clean', '--reason', 'adopted block-context proposal',
                    '--cite', 'cross_a.py:4', '--repo', $crossRoot4c
                ))
            }
        }
        $csTurnOut = Invoke-Checked -Stage 'cross_stage turn 4c' -Expect 4 -Capture -CommandLine ($Launcher + @(
            $Cmd.turn, '--proof', $crossProof4c,
            '--answers', "function-context=$($csAns['function-context'])",
            '--answers', "module-context=$($csAns['module-context'])",
            '--proof-out', $crossTurn1Proof4c
        ))
        Assert-ContainsAll -Stage 'cross_stage turn 4c' -Text ($csTurnOut -join "`n") -Needles @(
            'for the chief -- advisory notes:', 'cross_a.py@b1: stage 4a:'
        )
        $prevProof = $crossTurn1Proof4c
        $dispSpecs = @(
            @('cross_a.py@a1', 'accept reworded docstring on target'),
            @('cross_a.py@b1', 'accept replacement note at vacated b1'),
            @('cross_a.py@b2', 'accept updated remaining gap paragraph')
        )
        for ($idx = 0; $idx -lt $dispSpecs.Count; $idx++) {
            $nextProof = Join-Path $Run "cross-4c-disp$($idx + 1).json"
            $isLast = ($idx -eq ($dispSpecs.Count - 1))
            $expectRc = if ($isLast) { 0 } else { 4 }
            $outArgs = if ($isLast) { @('--out', $crossChief4c) } else { @() }
            Invoke-Checked -Stage "cross_stage disposition 4c $($dispSpecs[$idx][0])" -Expect $expectRc -CommandLine ($Launcher + @(
                $Cmd.disposition, '--proof', $prevProof, '--proof-out', $nextProof
            ) + $outArgs + @(
                '--address', $dispSpecs[$idx][0], '--ruling', 'taken_in',
                '--side', 'block-context', '--reason', $dispSpecs[$idx][1]
            ))
            $prevProof = $nextProof
        }
        Assert-Exists -Stage 'cross_stage disposition 4c chief' -Path $crossChief4c
        Invoke-Checked -Stage 'cross_stage close 4c' -CommandLine ($Launcher + @(
            $Cmd.stage, 'close', '--jacket', $CrossJacket, '--stage', '4c',
            '--chief', $crossChief4c
        ))
        # Stage 7a / 7b: full proof, prove_unchanged, lost, selective --only refusal.
        Invoke-Checked -Stage 'cross_stage proof' -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $CrossJacket, '--repo', $CrossRepo,
            '--out', $CrossOut
        ))
        $crossPages = Join-Path $CrossOut 'pages'
        $draftedCrossA = Get-Content -LiteralPath (Join-Path $crossPages 'cross_a.py') -Raw
        Assert-ContainsAll -Stage 'cross_stage proof cross_a.py' -Text $draftedCrossA -Needles @(
            '# Replacement note on x.',
            '# Kept first updated.',
            '"""Return x from target."""'
        )
        $draftedCrossB = Get-Content -LiteralPath (Join-Path $crossPages 'cross_b.py') -Raw
        Assert-ContainsAll -Stage 'cross_stage proof cross_b.py' -Text $draftedCrossB -Needles @('# Vacated note.')
        $csProveOut = Invoke-Checked -Stage 'cross_stage prove_unchanged' -Capture -CommandLine ($Launcher + @(
            $Cmd.prove_unchanged, '--drafts', $crossPages, '--repo', $CrossRepo,
            '--imprimatur', (Join-Path $CrossOut 'imprimatur.json'),
            'cross_a.py', 'cross_b.py'
        ))
        Assert-ContainsAll -Stage 'cross_stage prove_unchanged' -Text ($csProveOut -join "`n") -Needles @('2 proven.')
        $csLostOut = Invoke-Checked -Stage 'cross_stage lost' -Capture -CommandLine ($Launcher + @(
            $Cmd.lost, '--repo', $CrossRepo, '--jacket', $CrossJacket,
            $crossPages
        ))
        $csLostText = $csLostOut -join "`n"
        if ($csLostText.Contains('Vacated note.')) {
            Write-Host 'stage failed: cross_stage lost'
            Write-Host 'moved Vacated note. should not be reported lost:'
            $csLostOut | Out-Host
            exit 1
        }
        Assert-ContainsAll -Stage 'cross_stage lost' -Text $csLostText -Needles @('Kept first.', 'Movable second.')
        $csSelectiveOut = Invoke-Checked -Stage 'cross_stage selective proof refused' -Expect 1 -Capture -AndErrors -CommandLine ($Launcher + @(
            $Cmd.proof, '--jacket', $CrossJacket, '--repo', $CrossRepo,
            '--only', '4c:cross_a.py@b1', '--out', $CrossSelectiveOut
        ))
        Assert-ContainsAll -Stage 'cross_stage selective proof refused' -Text ($csSelectiveOut -join "`n") -Needles @(
            'depends on omitted', '4a:cross_a.py@b1'
        )
        Assert-NotWritten -Stage 'cross_stage selective proof refused' -Paths @($CrossSelectiveOut)
        Assert-SameHashes -Stage 'cross_stage repo unchanged' -Dir $CrossRepo -Expected $crossHashes
    }
}

# $PSBoundParameters tells "not given" (run every stage) from "given
# empty" (refused), which $Stop alone cannot: both read as falsy.
if ($PSBoundParameters.ContainsKey('Stop') -and
    ($Stop -eq '' -or $Stages.Keys -notcontains $Stop)) {
    Write-Host "unknown -Stop value: '$Stop' (valid: $($Stages.Keys -join ', '))"
    exit 1
}

# Created here, after every refusal above, at the point its existence is
# checked, rather than checked with Test-Path and created later -- so
# nothing can be written into $Run between the check and the creation by
# two runs racing on the same name, and no refusal above leaves an empty
# $Run behind.
try {
    New-Item -ItemType Directory -Path $Run -ErrorAction Stop | Out-Null
} catch [System.IO.IOException] {
    if ($_.FullyQualifiedErrorId -eq 'DirectoryExist,Microsoft.PowerShell.Commands.NewItemCommand') {
        Write-Host "run directory already exists: $Run"
        exit 1
    }
    throw
}

try {
    Set-Location $RepoRoot

    foreach ($stageName in $Stages.Keys) {
        & $Stages[$stageName]
        # A stage that fails exits above, so this line names a section that
        # ran to its end; the full-run gate reads one per section.
        Write-Host "section passed: $stageName"
        if ($Stop -eq $stageName) {
            break
        }
    }

    Write-Output $Run
}
finally {
    Set-Location $CallerLocation
}

# Without this an in-process caller's $LASTEXITCODE would hold the last
# native command's code -- collate's expected 4, for a run stopped there.
exit 0
