$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$scenario = $env:LIVE_SCENARIO
$installerHash4 = '0d239952e51359a863a19f634b53b5d87f0dcb97458d4d07e62680267d83cdec'
$installerHash5 = '20df1cb69ecd09c85ea81a8b0a966204228e4afcfc27a0c2852992423756e975'
$beta5Commit = '7cd18943562e3a4c19dd0faa8e552ce6e9c52839'
$beta5ExeHash = '9853301576827edc5d8fdf127ae2709638ae353c103eda5f642ed7733c6df5b5'
$beta5AsarHash = 'bc4a7091863bd2bb35d5ddc57f127f6b1a953d99f0999bd2084d3a8509a565b6'
$root = 'C:\' + ('d' * 33) + '\DSHark'
$temp = if ($env:LIVE_TEMP_LENGTH -eq 'long') { 'C:\' + ('t' * 29) } else { 'C:\t' }
$testHome = 'C:\dshark-qa-live'
$appData = $env:APPDATA
$shellData = Join-Path $appData 'dshark'
$dataDir = Join-Path $testHome 'data'
$workspace = Join-Path $testHome 'workspace'
$beta4File = Join-Path $env:RUNNER_TEMP 'live-beta4.exe'
$cuaHome = Join-Path $env:RUNNER_TEMP 'live-cua'
$beforeTree = @()
$liveApp = $null
$uiText = ''

function Write-Config($label, $dir) {
  $config = Get-Content -LiteralPath (Join-Path $dir 'resources\release-config.json') -Raw | ConvertFrom-Json
  $summary = [ordered]@{ betaVersion = $config.betaVersion; releaseCommit = $config.releaseCommit; desktopRuntime = $config.desktopRuntime }
  Write-Host "LIVE:release-config phase=$label json=$($summary | ConvertTo-Json -Compress)"
  return $config
}

function Get-Tree($dir) {
  if (!(Test-Path -LiteralPath $dir)) { return @() }
  return @(Get-ChildItem -LiteralPath $dir -Force -Recurse | ForEach-Object {
    $relative = $_.FullName.Substring($dir.Length).TrimStart('\')
    if ($_.PSIsContainer) { "D $relative" } else { "F $relative" }
  } | Sort-Object)
}

function Get-InstallProcesses($dir) {
  $prefix = $dir.TrimEnd('\') + '\'
  return @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.ExecutablePath -and $_.ExecutablePath.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
  } | ForEach-Object {
    $relative = $_.ExecutablePath.Substring($prefix.Length)
    [pscustomobject]@{ pid = $_.ProcessId; parent = $_.ParentProcessId; exe = $relative }
  } | Sort-Object pid)
}

function Write-ProcessState($phase) {
  $processes = Get-InstallProcesses $root
  Write-Host "LIVE:processes phase=$phase count=$($processes.Count)"
  foreach ($process in $processes) { Write-Host "LIVE:process phase=$phase pid=$($process.pid) parent=$($process.parent) exe=$($process.exe)" }
  return $processes
}

function Write-LockBlockers($dir) {
  try {
    if (-not ('LiveRestartManager' -as [type])) {
      Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class LiveRestartManager {
  [StructLayout(LayoutKind.Sequential)] public struct FileTime { public uint low; public uint high; }
  [StructLayout(LayoutKind.Sequential)] public struct UniqueProcess { public int pid; public FileTime started; }
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct ProcessInfo {
    public UniqueProcess process;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=256)] public string appName;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst=64)] public string serviceName;
    public int appType;
    public uint appStatus;
    public uint sessionId;
    [MarshalAs(UnmanagedType.Bool)] public bool restartable;
  }
  [DllImport("rstrtmgr.dll", CharSet=CharSet.Unicode)] static extern int RmStartSession(out uint handle, int flags, string key);
  [DllImport("rstrtmgr.dll")] static extern int RmEndSession(uint handle);
  [DllImport("rstrtmgr.dll", CharSet=CharSet.Unicode)] static extern int RmRegisterResources(uint handle, uint count, string[] files, uint appCount, IntPtr apps, uint serviceCount, IntPtr services);
  [DllImport("rstrtmgr.dll")] static extern int RmGetList(uint handle, out uint needed, ref uint count, IntPtr infos, ref uint reasons);
  public static string[] Find(string[] files) {
    uint handle; int rc = RmStartSession(out handle, 0, Guid.NewGuid().ToString("N"));
    if (rc != 0) return new[] { "Restart Manager start error=" + rc };
    try {
      rc = RmRegisterResources(handle, (uint)files.Length, files, 0, IntPtr.Zero, 0, IntPtr.Zero);
      if (rc != 0) return new[] { "Restart Manager registration error=" + rc };
      uint needed, count = 0, reasons = 0;
      rc = RmGetList(handle, out needed, ref count, IntPtr.Zero, ref reasons);
      if (rc != 234 && rc != 0) return new[] { "Restart Manager query error=" + rc };
      if (needed == 0) return Array.Empty<string>();
      int size = Marshal.SizeOf(typeof(ProcessInfo));
      IntPtr buffer = Marshal.AllocHGlobal(size * (int)needed);
      try {
        count = needed; rc = RmGetList(handle, out needed, ref count, buffer, ref reasons);
        if (rc != 0) return new[] { "Restart Manager result error=" + rc };
        var results = new List<string>();
        for (int i = 0; i < count; i++) {
          var info = (ProcessInfo)Marshal.PtrToStructure(IntPtr.Add(buffer, i * size), typeof(ProcessInfo));
          results.Add("pid=" + info.process.pid + " app=" + (info.appName ?? "") + " type=" + info.appType + " status=" + info.appStatus);
        }
        return results.ToArray();
      } finally { Marshal.FreeHGlobal(buffer); }
    } finally { RmEndSession(handle); }
  }
}
'@
    }
    $files = @(Get-ChildItem -LiteralPath $dir -Force -Recurse -File | Select-Object -ExpandProperty FullName)
    $blockers = [LiveRestartManager]::Find($files)
    if ($blockers.Count -eq 0) { Write-Host 'LIVE:lock-blockers count=0' }
    else { foreach ($blocker in $blockers) { Write-Host "LIVE:lock-blocker $blocker" } }
    return $blockers.Count
  } catch { Write-Host 'LIVE:lock-blockers query=failed'; return -1 }
}

function Write-UpdateLog($path) {
  if (!(Test-Path -LiteralPath $path)) { return }
  $lines = Get-Content -LiteralPath $path -ErrorAction SilentlyContinue | Where-Object {
    $_ -match '(?i)update failed|failed to uninstall|uninstall.*files|download.*failed|update .*downloaded'
  } | Select-Object -Last 20
  foreach ($line in $lines) {
    $clean = $line -replace [regex]::Escape($testHome), '<fixture>'
    $clean = $clean -replace '[A-Za-z]:\\[^\r\n"<>|]{1,200}', '<path>'
    Write-Host "LIVE:update-log $clean"
  }
}

try {
  if ($scenario -notin @('short-temp', 'long-temp', 'long-temp-excluded-engine')) { throw 'Unexpected scenario' }
  if (Test-Path -LiteralPath $root) { throw 'Install path already exists on the supposedly fresh runner' }
  if (Test-Path -LiteralPath $temp) { throw 'TEMP path already exists on the supposedly fresh runner' }
  if (Test-Path -LiteralPath $shellData) { throw 'Default DSHark userData already exists on the supposedly fresh runner' }
  if ($root.Length -ne 43) { throw "Install path length mismatch: $($root.Length)" }
  if ($env:LIVE_TEMP_LENGTH -eq 'long' -and $temp.Length -ne 32) { throw "Long TEMP length mismatch: $($temp.Length)" }
  New-Item -ItemType Directory -Path $temp,$shellData,$dataDir,$workspace -Force | Out-Null
  $env:TEMP = $temp
  $env:TMP = $temp
  Remove-Item Env:DSHARK_HOME -ErrorAction SilentlyContinue
  Remove-Item Env:DSH_HOME -ErrorAction SilentlyContinue
  Remove-Item Env:DSHARK_UPDATE_URL -ErrorAction SilentlyContinue
  $env:DSHARK_SHELL_DATA = $shellData
  $locations = [ordered]@{ dataDir = $dataDir; workspace = $workspace }
  [IO.File]::WriteAllText((Join-Path $shellData 'locations.json'), ($locations | ConvertTo-Json -Compress), (New-Object System.Text.UTF8Encoding($false)))
  [IO.File]::WriteAllText((Join-Path $shellData 'update-channel.json'), '"beta"', (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "LIVE:setup scenario=$scenario tempLength=$($temp.Length) installLength=$($root.Length) tempVolume=C installVolume=C profile=runner-default-userData synthetic=true dsharkHome=unset channel=beta"

  $releaseList = Invoke-RestMethod -Uri 'https://api.github.com/repos/c47-dev/dshark-releases/releases?per_page=100' -Headers @{ Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28' } -TimeoutSec 30
  $betaTags = @($releaseList | Where-Object { $_.draft -eq $false -and $_.prerelease -eq $true -and $_.tag_name -match '^v(\d+)\.(\d+)\.(\d+)-beta\.(\d+)$' } | ForEach-Object {
    $match = [regex]::Match($_.tag_name, '^v(\d+)\.(\d+)\.(\d+)-beta\.(\d+)$')
    [pscustomobject]@{ tag = $_.tag_name; major = [int]$match.Groups[1].Value; minor = [int]$match.Groups[2].Value; patch = [int]$match.Groups[3].Value; beta = [int]$match.Groups[4].Value }
  } | Sort-Object @{ Expression = 'major'; Descending = $true }, @{ Expression = 'minor'; Descending = $true }, @{ Expression = 'patch'; Descending = $true }, @{ Expression = 'beta'; Descending = $true })
  $liveLatest = $betaTags | Select-Object -First 1
  Write-Host "LIVE:public-latest-beta=$($liveLatest.tag)"
  if ($liveLatest.tag -ne 'v0.0.12-beta.5') { throw 'Live Beta channel no longer resolves to the signed-off Beta 5 test target' }
  $release5 = Invoke-RestMethod -Uri 'https://api.github.com/repos/c47-dev/dshark-releases/releases/tags/v0.0.12-beta.5' -Headers @{ Accept = 'application/vnd.github+json'; 'X-GitHub-Api-Version' = '2022-11-28' } -TimeoutSec 30
  $asset5 = $release5.assets | Where-Object { $_.name -eq 'DSHark-0.0.12-win-x64.exe' }
  if ($asset5.digest -ne "sha256:$installerHash5") { throw 'Public Beta 5 installer digest differs from the signed-off hash' }
  Write-Host "LIVE:public-beta5-installer digest=$($asset5.digest) size=$($asset5.size)"

  curl.exe --retry 3 -fsSL 'https://github.com/c47-dev/dshark-releases/releases/download/v0.0.12-beta.4/DSHark-0.0.12-win-x64.exe' -o $beta4File
  if ($LASTEXITCODE -ne 0 -or (Get-FileHash -LiteralPath $beta4File -Algorithm SHA256).Hash -ne $installerHash4) { throw 'Public Beta 4 installer download or signed-off hash check failed' }
  Write-Host "LIVE:public-beta4-installer digest=sha256:$installerHash4"

  $install = Start-Process -FilePath $beta4File -ArgumentList @('/S', "/D=$root") -PassThru -Wait
  if ($install.ExitCode -ne 0) { throw "Beta 4 installer failed with exit code $($install.ExitCode)" }
  $config4 = Write-Config 'before' $root
  if ($config4.betaVersion -ne '0.0.12-beta.4') { throw 'Installed baseline is not Beta 4' }
  if ($config4.desktopRuntime -ne 'native') { throw 'Installed baseline is not the native desktop build' }
  $packagedCua = Join-Path $root 'resources\app.asar.unpacked\node_modules\@trycua\cua-driver\package.json'
  if (!(Test-Path -LiteralPath $packagedCua)) { throw 'Installed Beta 4 native CUA package metadata is missing' }
  $cuaVersion = (Get-Content -LiteralPath $packagedCua -Raw | ConvertFrom-Json).version
  if ($cuaVersion -ne '0.28.0') { throw "Unexpected packaged CUA driver version $cuaVersion" }
  New-Item -ItemType Directory -Path $cuaHome -Force | Out-Null
  $cuaManifest = Join-Path $cuaHome 'package.json'
  if (!(Test-Path -LiteralPath $cuaManifest)) { [IO.File]::WriteAllText($cuaManifest, '{}', (New-Object System.Text.UTF8Encoding($false))) }
  $npmArguments = @('install', '--prefix', $cuaHome, '--no-save', '--ignore-scripts', "@trycua/cua-driver@$cuaVersion")
  if ($scenario -eq 'long-temp-excluded-engine') { $npmArguments += '@electron/asar@3.4.1' }
  & npm @npmArguments
  if ($LASTEXITCODE -ne 0) { throw 'Could not provision the matching native CUA driver outside the install root' }
  $runnerCua = Join-Path $cuaHome 'node_modules\@trycua\cua-driver\dist\index.js'
  if (!(Test-Path -LiteralPath $runnerCua)) { throw 'Runner-side native CUA driver install is incomplete' }
  Write-Host "LIVE:cua-driver version=$cuaVersion location=runner-temp install-root-unlocked=true"

  if ($scenario -eq 'long-temp-excluded-engine') {
    $duplicate = Join-Path $root 'resources\app.asar.unpacked\node_modules\@deepseek-ai\libreoffice-kit\node_modules\@deepseek-ai\libreoffice-kit-win32-x64'
    $original = Join-Path $root 'resources\node_modules\@deepseek-ai\libreoffice-kit-win32-x64'
    if (!(Test-Path -LiteralPath $duplicate -PathType Container)) { throw 'Beta 4 duplicate LibreOffice engine directory is missing' }
    if (!(Test-Path -LiteralPath $original -PathType Container)) { throw 'Beta 4 original LibreOffice engine directory is missing' }
    & node .github/scripts/live-repack.cjs $cuaManifest $root $testHome
    if ($LASTEXITCODE -ne 0) { throw 'Could not rebuild the disposable Beta 4 archive without the duplicate engine' }
    if (!(Test-Path -LiteralPath $original -PathType Container) -or (Test-Path -LiteralPath $duplicate)) { throw 'Archive repack did not preserve the original engine and remove only the duplicate' }
    Write-Host 'LIVE:fixture duplicate-engine=removed asar-index=rebuilt original-engine=present'
  }

  $beforeTree = Get-Tree $root
  Write-Host "LIVE:installed-tree phase=before count=$($beforeTree.Count)"
  $env:DSHARK_APP = '1'
  $env:DSHARK_PORT = '0'
  $env:DSH_TELEMETRY_DISABLED = '1'
  $liveApp = Start-Process -FilePath (Join-Path $root 'DSHark.exe') -ArgumentList '--force-renderer-accessibility=complete' -PassThru
  Write-Host "LIVE:launch-beta4 pid=$($liveApp.Id)"
  $uiOutput = @(& node .github/scripts/live-beta5-ui.mjs $root $liveApp.Id $scenario $runnerCua)
  $uiExit = $LASTEXITCODE
  $uiText = $uiOutput -join [Environment]::NewLine
  foreach ($line in $uiOutput) { Write-Host $line }
  if ($uiExit -ne 0) {
    $uiFailure = [regex]::Match($uiText, 'LIVE:ui-failure scenario=[^ ]+ reason=(?<reason>[^\r\n]+)')
    if ($uiFailure.Success) { throw $uiFailure.Groups['reason'].Value }
    throw "CUA GUI update flow failed with exit code $uiExit"
  }
  $relaunchMatch = [regex]::Match($uiText, 'LIVE:ui post-relaunch=verified .*?pid=(\d+)')
  if (!$relaunchMatch.Success) { throw 'CUA did not report the automatic Beta 5 relaunch PID' }
  $updatedPid = [int]$relaunchMatch.Groups[1].Value
  if ($updatedPid -eq $liveApp.Id) { throw 'Updater reused the Beta 4 PID instead of launching the updated application' }

  $config5 = Write-Config 'after' $root
  if ($config5.betaVersion -ne '0.0.12-beta.5') { throw 'Installed release-config did not advance to Beta 5' }
  if ($config5.releaseCommit -ne $beta5Commit) { throw 'Installed Beta 5 release-config commit differs from the signed-off target' }
  $actualExeHash = (Get-FileHash -LiteralPath (Join-Path $root 'DSHark.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
  $actualAsarHash = (Get-FileHash -LiteralPath (Join-Path $root 'resources\app.asar') -Algorithm SHA256).Hash.ToLowerInvariant()
  Write-Host "LIVE:binary-validation releaseCommit=$($config5.releaseCommit) exeSha256=$actualExeHash appAsarSha256=$actualAsarHash"
  if ($actualExeHash -ne $beta5ExeHash) { throw 'Installed DSHark.exe hash differs from signed-off Beta 5' }
  if ($actualAsarHash -ne $beta5AsarHash) { throw 'Installed app.asar hash differs from signed-off Beta 5' }
  $afterTree = Get-Tree $root
  $added = @(Compare-Object -ReferenceObject $beforeTree -DifferenceObject $afterTree | Where-Object SideIndicator -eq '=>' | Select-Object -ExpandProperty InputObject)
  $removed = @(Compare-Object -ReferenceObject $beforeTree -DifferenceObject $afterTree | Where-Object SideIndicator -eq '<=' | Select-Object -ExpandProperty InputObject)
  Write-Host "LIVE:installed-tree phase=after count=$($afterTree.Count) added=$($added.Count) removed=$($removed.Count)"
  foreach ($entry in ($added | Select-Object -First 80)) { Write-Host "LIVE:tree-added $entry" }
  foreach ($entry in ($removed | Select-Object -First 80)) { Write-Host "LIVE:tree-removed $entry" }
  $processes = Write-ProcessState 'after-relaunch'
  $relaunchProcess = @($processes | Where-Object { $_.pid -eq $updatedPid -and $_.exe -eq 'DSHark.exe' })
  if (!$relaunchProcess) { throw 'CUA-confirmed Beta 5 PID is not running from the install root after relaunch' }
  Write-Host "LIVE:relaunch-process pid=$updatedPid installRoot=$root exe=DSHark.exe"
  $channelFile = Join-Path $shellData 'update-channel.json'
  if (!(Test-Path -LiteralPath $channelFile) -or (Get-Content -LiteralPath $channelFile -Raw | ConvertFrom-Json) -ne 'beta') { throw 'Beta channel selection was not saved in the synthetic app profile' }
  Write-Host "LIVE:channel-file value=beta"
  Write-UpdateLog (Join-Path $shellData 'logs\main.log')
  Write-Host "LIVE:PASS scenario=$scenario beta4=launched beta5=installed app=running channel=beta"
} catch {
  $failureMessage = $_.Exception.Message
  Write-Host "LIVE:FAIL scenario=$scenario reason=$failureMessage"
  $failureConfig = $null
  $processes = @()
  $lockBlockerCount = -1
  if (Test-Path -LiteralPath $root) {
    try { $failureConfig = Write-Config 'failure' $root } catch {}
    if ($beforeTree.Count) {
      $currentTree = Get-Tree $root
      $added = @(Compare-Object -ReferenceObject $beforeTree -DifferenceObject $currentTree | Where-Object SideIndicator -eq '=>' | Select-Object -ExpandProperty InputObject)
      $removed = @(Compare-Object -ReferenceObject $beforeTree -DifferenceObject $currentTree | Where-Object SideIndicator -eq '<=' | Select-Object -ExpandProperty InputObject)
      Write-Host "LIVE:installed-tree phase=failure count=$($currentTree.Count) added=$($added.Count) removed=$($removed.Count)"
      foreach ($entry in ($added | Select-Object -First 80)) { Write-Host "LIVE:tree-added $entry" }
      foreach ($entry in ($removed | Select-Object -First 80)) { Write-Host "LIVE:tree-removed $entry" }
    }
    $processes = @(Write-ProcessState 'failure')
    $lockBlockerCount = Write-LockBlockers $root
    Write-UpdateLog (Join-Path $shellData 'logs\main.log')
  }
  $uiFailureReason = [regex]::Match($uiText, 'LIVE:ui-failure scenario=[^ ]+ reason=(?<reason>[^\r\n]+)')
  $dialogConfirmed = $uiText -match 'LIVE:ui install-dialog-confirm dispatch=verified prompt=closed'
  $beta4PidExited = $uiText -match 'LIVE:ui beta4-pid=exited-within-30s'
  if ($scenario -eq 'long-temp' -and $uiFailureReason.Success -and $uiFailureReason.Groups['reason'].Value -eq 'Setup reported failed to uninstall old application files: 2' -and $dialogConfirmed -and $beta4PidExited) {
    if (!$failureConfig -or $failureConfig.betaVersion -ne '0.0.12-beta.4') { throw 'Negative control did not leave Beta 4 release-config installed' }
    if ($processes.Count -ne 0) { throw 'Negative control left a process running from the install root' }
    if ($lockBlockerCount -ne 0) { throw 'Negative control still has Restart Manager lock blockers' }
    Write-Host 'LIVE:EXPECTED-NEGATIVE scenario=long-temp result=uninstall-code-2 betaVersion=0.0.12-beta.4 dialogConfirmed=true appExited=true installRootProcesses=0 lockBlockers=0'
    exit 0
  }
  exit 1
}
