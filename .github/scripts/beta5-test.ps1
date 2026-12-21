param($scenario)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$root = 'C:\'+('d'*33)+'\DSHark'
if (Test-Path $root) {throw 'Expected clean runner'}
$pending = Join-Path $env:LOCALAPPDATA 'dshark-updater\pending'
New-Item -ItemType Directory $pending -Force | Out-Null
$old = "$env:RUNNER_TEMP\beta4.exe"
$new = "$pending\DSHark-0.0.12-win-x64.exe"
function Fetch($n,$file,$hash){
  curl.exe --retry 3 -fsSL "https://github.com/c47-dev/dshark-releases/releases/download/v0.0.12-beta.$n/DSHark-0.0.12-win-x64.exe" -o $file
  if ($LASTEXITCODE -ne 0 -or (Get-FileHash $file).Hash -ne $hash) {throw "Download failed $n"}
}
Fetch 4 $old '0d239952e51359a863a19f634b53b5d87f0dcb97458d4d07e62680267d83cdec'
Fetch 5 $new '20df1cb69ecd09c85ea81a8b0a966204228e4afcfc27a0c2852992423756e975'
function Install($file,$argsLine) {
  $p=Start-Process $file -ArgumentList $argsLine -PassThru
  if (!$p.WaitForExit(240000)) { throw 'Timed out' }
  Write-Host "exit=$($p.ExitCode)"
}
function Version($dir) {
  $build=Get-Content "$dir\resources\release-config.json" -Raw | ConvertFrom-Json
  Write-Host "Installed $($build.betaVersion) $($build.releaseCommit)"
  return $build.betaVersion
}
$env:TMP=$env:TEMP='C:\ds-tmp'
New-Item -ItemType Directory $env:TEMP -Force | Out-Null
Install $old "/S /D=$root"
if ((Version $root) -ne '0.0.12-beta.4') {throw 'baseline'}
if ($scenario -eq 'recovery') {
  $lock=[IO.File]::OpenRead("$root\resources\app.asar")
  try {
    try { [IO.Directory]::Move($root,"$root-bak") } catch { Write-Host "Move failed $($_.Exception.GetBaseException().Message)" }
    if (Test-Path "$root-bak") { [IO.Directory]::Move("$root-bak",$root); throw 'fixture did not block rename' }
    cmd.exe /d /c .github\scripts\DSHark-Beta5.cmd
    if ($LASTEXITCODE -ne 0) {throw 'recovery'}
    if ((Version $root) -ne '0.0.12-beta.4') {throw 'baseline modified'}
    if ((Version "$env:LOCALAPPDATA\DSHark-B5") -ne '0.0.12-beta.5') {throw 'wrong recovered version'}
  } finally { $lock.Dispose() }
} else {
  if ($scenario -eq 'normal') {
    $env:TMP=$env:TEMP='C:\'+('t'*29)
    New-Item -ItemType Directory $env:TEMP -Force | Out-Null
  }
  Write-Host "TEMP length=$($env:TEMP.Length) root length=$($root.Length)"
  Install $new '--updated /S'
  if ((Version $root) -ne '0.0.12-beta.5') {throw 'upgrade'}
}
