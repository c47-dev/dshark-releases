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
$env:TMP=$env:TEMP='C:\'+('t'*29)
New-Item -ItemType Directory $env:TEMP -Force | Out-Null
$side="$env:LOCALAPPDATA\DSHark-B5"
cmd.exe /d /c .github\scripts\DSHark-Beta5.cmd
if ($LASTEXITCODE -ne 0 -or (Version $side) -ne '0.0.12-beta.5') {throw 'fixture'}
$held=if ($scenario -eq 'rollback') { 'resources\app.asar' } else { 'ffmpeg.dll' }
$before=(Get-FileHash "$root\DSHark.exe").Hash
$lock=[IO.File]::OpenRead("$root\$held")
try {
  try { [IO.Directory]::Move($root,"$root-bak") } catch { Write-Host "Fixture: $($_.Exception.GetBaseException().Message)" }
  if (Test-Path "$root-bak") { throw 'expected locked root' }
  if ($scenario -eq 'nsis') {
    $env:TMP=$env:TEMP=$env:USERPROFILE
    $p=Start-Process $new -ArgumentList '--updated /S' -PassThru
    if (!$p.WaitForExit(180000)) { throw 'NSIS stalled with unchanged file locked' }
    Write-Host "Short temp with lock exit=$($p.ExitCode)"
    if ((Version $root) -ne '0.0.12-beta.4') { throw 'did not reproduce stale version' }
    if ($p.ExitCode -eq 0) { Write-Host 'Installer reported success without changing the version' }
  }
  cmd.exe /d /c .github\scripts\DSHark-Patch.cmd
  if ($scenario -eq 'rollback') {
    if ($LASTEXITCODE -eq 0 -or (Get-FileHash "$root\DSHark.exe").Hash -ne $before -or (Version $root) -ne '0.0.12-beta.4' -or !(Test-Path $side)) {throw 'rollback'}
    Write-Host 'Rollback verified'
  } elseif ($LASTEXITCODE -ne 0) {throw 'patch failed'}
} finally { $lock.Dispose() }
if ($scenario -eq 'rollback') {
  cmd.exe /d /c .github\scripts\DSHark-Patch.cmd
  if ($LASTEXITCODE -ne 0) {throw 'retry'}
}
if ((Version $root) -ne '0.0.12-beta.5') {throw 'stale original'}
if (Test-Path $side) {throw 'duplicate'}
if (Test-Path (Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'DSHark Beta 5.lnk')) {throw 'stale shortcut'}
