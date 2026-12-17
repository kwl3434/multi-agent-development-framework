# ai-setup: Claude Code, Codex, Antigravity(agy) 설치와 공통 지침·스킬 연결 (Windows)
# Run from a reviewed checkout with pwsh -File ./install.ps1
# 여러 번 실행해도 된다. 기존 지침은 지우지 않고 ai-setup 구역만 바꾼다.
& {
$ErrorActionPreference = 'Stop'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
$base = $PSScriptRoot
if (!$base) { throw 'Run this installer from a local checkout.' }
& python -I (Join-Path $base 'verify.py')
if ($LASTEXITCODE -ne 0) { throw 'Integrity check failed' }
$root = if ($env:AI_SETUP_HOME) { $env:AI_SETUP_HOME } else { $env:USERPROFILE }
$utf8 = New-Object Text.UTF8Encoding $false

function Get-SetupFile($name) {

    return [IO.File]::ReadAllText((Join-Path $base $name), $utf8)
}
function Save-SetupFile($path, $text) {
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    [IO.File]::WriteAllText($path, $text, $utf8)
}
function Test-Tool($name) { [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function Update-SessionPath {
    $saved = @([Environment]::GetEnvironmentVariable('Path', 'User'), [Environment]::GetEnvironmentVariable('Path', 'Machine')) -split ';'
    $known = @("$env:USERPROFILE\.local\bin", "$env:LOCALAPPDATA\agy\bin")
    $have = $env:Path -split ';'
    $env:Path = (@($have) + @(@($saved) + $known | Where-Object { $_ -and $have -notcontains $_ }) | Where-Object { $_ }) -join ';'
}

Write-Host "`n[1/3] 프로그램 설치"
Update-SessionPath
$tools = @(
    @('claude', 'Claude Code', 'https://claude.ai/install.ps1'),
    @('codex', 'Codex', 'https://chatgpt.com/codex/install.ps1'),
    @('agy', 'Antigravity', 'https://antigravity.google/cli/install.ps1')
)
foreach ($t in $tools) {
    if (Test-Tool $t[0]) { Write-Host "  있음  $($t[1])"; continue }
    if ($env:AI_SETUP_SKIP_INSTALL -or $env:AI_SETUP_INSTALL_TOOLS -ne '1') { Write-Host "  선택 설치  $($t[1])"; continue }
    $expected = [Environment]::GetEnvironmentVariable("AI_SETUP_SHA256_" + $t[0].ToUpperInvariant())
    if ($expected -notmatch '^[0-9a-f]{64}$') { throw "Missing SHA256 for $($t[0])" }
    $temp = Join-Path ([IO.Path]::GetTempPath()) ("ai-" + [guid]::NewGuid() + ".ps1")
    try {
        Invoke-WebRequest -Uri $t[2] -OutFile $temp -UseBasicParsing
        if ((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ne $expected) { throw 'SHA256 mismatch' }
        & powershell -NoProfile -File $temp
        if ($LASTEXITCODE) { throw 'Vendor installer failed' }
    } finally { if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp } }
    Update-SessionPath
}

Write-Host "`n[2/3] 공통 지침과 스킬 연결"
$start = '<!-- ai-setup:start -->'; $end = '<!-- ai-setup:end -->'
$block = "$start`n" + (Get-SetupFile 'AGENTS.md').Trim() + "`n$end"
foreach ($rel in '.claude\CLAUDE.md', '.codex\AGENTS.md', '.gemini\AGENTS.md') {
    $path = Join-Path $root $rel
    $old = if (Test-Path $path) { [IO.File]::ReadAllText($path, $utf8) } else { '' }
    $a = $old.IndexOf($start); $b = $old.IndexOf($end)
    if ($a -ge 0 -and $b -gt $a) { $new = $old.Substring(0, $a) + $block + $old.Substring($b + $end.Length) }
    elseif ($old.Trim()) { $new = $old.TrimEnd() + "`n`n$block`n" }
    else { $new = "$block`n" }
    if ($new -ne $old) {
        if ($old) { Copy-Item $path "$path.ai-setup.bak" -Force }
        Save-SetupFile $path $new
    }
    Write-Host "  지침  $path"
}
# Claude는 .claude\skills, Codex와 agy는 .agents\skills를 읽는다
Save-SetupFile (Join-Path $root ".ai-setup/manage.py") (Get-SetupFile "manage.py")
foreach ($file in 'agy-design/SKILL.md', 'ai-team/SKILL.md', 'data-license/SKILL.md', 'design-review/SKILL.md', 'feedback-apply/SKILL.md', 'project-handoff/SKILL.md', 'project-handoff/scripts/snapshot.py', 'safe-deploy/SKILL.md', 'safe-deploy/scripts/compare_live.py', 'simulation-test/SKILL.md', 'verified-research/SKILL.md', 'verified-research/scripts/check_quotes.py', 'web-walkthrough/SKILL.md', 'web-walkthrough/scripts/walk.mjs') {
    $text = Get-SetupFile "skills/$file"
    foreach ($dir in '.claude/skills', '.agents/skills') {
        $tool = $dir.Split("/")[0]
        $skill = $file.Split("/")[0]
        if (Test-Path (Join-Path $root ".ai-setup/disabled/$tool/$skill")) { continue }
        Save-SetupFile (Join-Path $root "$dir/$file") $text
    }
    Write-Host "  스킬  $file"
}

Write-Host "`n[3/3] 연결 확인"
function Show-Status($name, $ok, $todo) { if ($ok) { Write-Host "  [연결됨] $name" } else { Write-Host "  [필요함] $name  ->  $todo" } }
function Test-Login($name, [string[]]$arguments) {
    if (-not (Test-Tool $name)) { return $false }
    $ErrorActionPreference = 'Continue'
    & $name @arguments *> $null
    return $LASTEXITCODE -eq 0
}
Show-Status 'Git' (Test-Tool 'git') 'winget install --id Git.Git -e'
Show-Status 'Claude Code 설치' (Test-Tool 'claude') 'README.md 참고'
Show-Status 'Claude 로그인' (Test-Login 'claude' @('auth', 'status')) 'claude 실행 후 로그인'
Show-Status 'Codex 로그인' (Test-Login 'codex' @('login', 'status')) 'codex login'
Show-Status 'Antigravity 로그인' (Test-Login 'agy' @('login', '--status')) 'agy login'
Write-Host "`n[필요함]이 있으면 화살표 오른쪽 명령을 입력하세요. 로그인은 직접 해야 합니다."
Write-Host "MCP와 커넥터는 각 계정이나 앱에서 연결합니다. 크롬 조작은 Claude in Chrome 확장 프로그램이 따로 필요합니다.`n"
}
