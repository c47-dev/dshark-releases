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
$copy="C:\old-uninstaller.exe"
Copy-Item "$root\Uninstall DSHark.exe" $copy
function Uninstall([int]$expected) {
  $p=Start-Process $copy -ArgumentList "/S /KEEP_APP_DATA /currentuser --keep-shortcuts --updated _?=$root" -PassThru
  if (!$p.WaitForExit(150000)) { throw 'Timed out' }
  Write-Host "TEMP length=$($env:TEMP.Length) exit=$($p.ExitCode) expected=$expected"
  if ($p.ExitCode -ne $expected) { throw 'unexpected result' }
}
$files=@(Get-ChildItem -LiteralPath $root -File -Recurse)
$long=@($files | Where-Object { $_.FullName.Length - $root.Length - 1 -ge 200 })
Write-Host "$($files.Count) files; $($long.Count) long"
$long | Sort-Object { $_.FullName.Length } -Descending | Select-Object -First 1 | ForEach-Object {Write-Host $_.FullName}
Uninstall 2
$after=@(Get-ChildItem -LiteralPath $root -File -Recurse)
Write-Host "After rollback: $($after.Count)"
if ($files.Count -ne $after.Count) { throw 'Rollback lost files' }
if ($scenario -eq 'names') {
  $kit="$root\resources\app.asar.unpacked\node_modules\@deepseek-ai\libreoffice-kit"
  $nested="$kit\node_modules\@deepseek-ai\libreoffice-kit-win32-x64"
  [IO.Directory]::Move($nested,'C:\excluded-engine')
  $env:ELECTRON_RUN_AS_NODE='1'
  & "$root\DSHark.exe" -e "const {createRequire}=require('node:module');const r=createRequire(process.argv[1]);const p=r.resolve('@deepseek-ai/libreoffice-kit-win32-x64/package.json');console.log(p,r(p).version);if(r(p).version!=='0.2.3')process.exit(1)" "$kit\lib\index.js"
  if ($LASTEXITCODE -ne 0) { throw 'engine' }
  Remove-Item Env:ELECTRON_RUN_AS_NODE
  $one=$long | Sort-Object { $_.FullName.Length } -Descending | Select-Object -First 1
  New-Item -ItemType Directory -Path $one.DirectoryName -Force | Out-Null
  [IO.File]::WriteAllText($one.FullName,'same path')
  Uninstall 2
  Rename-Item -LiteralPath $one.FullName -NewName 'short.patch'
  Uninstall 0
} else {
  $env:TMP=$env:TEMP=$env:USERPROFILE
  $lock=[IO.File]::OpenRead("$root\ffmpeg.dll")
  try { Uninstall 2 } finally { $lock.Dispose() }
  Install $new '--updated /S'
  if ((Version $root) -ne '0.0.12-beta.5') { throw 'stale original' }
}
