import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { pathToFileURL } from 'node:url'
import { join, resolve } from 'node:path'
import { setTimeout as delay } from 'node:timers/promises'

const [rootArg, initialPidArg, scenario, sdkArg] = process.argv.slice(2)
assert.ok(rootArg && initialPidArg && scenario && sdkArg, 'usage: node live-beta5-ui.mjs <install-root> <pid> <scenario> <runner-cua-sdk>')
const root = resolve(rootArg)
const exe = join(root, 'DSHark.exe')
const initialPid = Number(initialPidArg)
assert.ok(Number.isSafeInteger(initialPid) && initialPid > 0, 'invalid Beta 4 process ID')
assert.ok(existsSync(exe), 'installed DSHark executable is missing')
const resources = join(root, 'resources')
const sdkPath = resolve(sdkArg)
assert.ok(existsSync(sdkPath), 'runner-side native CUA driver package is unavailable')
const sdk = await import(pathToFileURL(sdkPath).href)
const driver = await sdk.CuaDriver.create()
const userData = process.env.DSHARK_SHELL_DATA
assert.ok(userData, 'synthetic DSHARK_SHELL_DATA is unavailable')
const channelPath = join(userData, 'update-channel.json')
const configPath = join(resources, 'release-config.json')
const wait = ms => delay(ms)
const textOf = element => [element.role, element.label, element.value, element.valueDescription].filter(Boolean).join(' ')
const labelOf = element => String(element.label ?? '').trim().replace(/^&/u, '').replace(/\s+/gu, ' ')
const isButton = element => /button/iu.test(element.role ?? '') && typeof element.elementToken === 'string' && element.elementToken.length > 0
const pageText = state => [state.treeMarkdown ?? '', ...(state.elements ?? []).map(textOf)].join(' ')
const hasSettings = state => (state.elements ?? []).some(element => isButton(element) && labelOf(element) === 'Settings & Profile')
const isAboutPage = state => /Version\s+0\.0\.12/iu.test(pageText(state)) && /Update/iu.test(pageText(state))
const processRunning = pid => {
  try { process.kill(pid, 0); return true } catch (error) { return error?.code === 'EPERM' }
}

function channel() {
  try { return JSON.parse(readFileSync(channelPath, 'utf8')) } catch { return undefined }
}

function installedVersion() {
  try { return JSON.parse(readFileSync(configPath, 'utf8')).betaVersion } catch { return undefined }
}

function uiDigest(snapshot) {
  const entries = (snapshot.elements ?? []).filter(element => /button|status|text|edit|radio|check|combo/iu.test(element.role ?? ''))
    .map(element => `${element.role}:${labelOf(element)}${element.value ? `=${String(element.value).slice(0, 100)}` : ''}`)
    .filter(value => value.length > 8)
    .slice(0, 45)
  return entries.join(' | ')
    .replace(/[A-Za-z]:\\[^\r\n"<>|]{1,180}/gu, '<path>')
    .replace(/[?&](?:token|key|password)=([^&\s]+)/giu, '$1=<hidden>')
}

async function windows(pid) {
  const result = await driver.listWindows({ ...(pid ? { pid } : {}), onScreenOnly: true })
  return (result.windows ?? []).filter(window => window.title === 'DSHark' && window.isOnScreen)
}

async function snapshot(window) {
  return await driver.getWindowState({
    pid: Number(window.pid),
    windowId: window.windowId,
    includeAccessibilityTree: true,
    includeScreenshot: false,
    maxElements: 550,
    maxDepth: 24,
  })
}

async function waitWindow(pid, timeoutMs, predicate = () => true) {
  const deadline = Date.now() + timeoutMs
  let last = 'no exact DSHark window'
  while (Date.now() < deadline) {
    const owned = await windows(pid).catch(error => { last = error.message; return [] })
    for (const window of owned) {
      try {
        const state = await snapshot(window)
        if (predicate(state, window)) return { window, state }
        last = uiDigest(state) || 'native window has no accessible content'
      } catch (error) { last = error.message }
    }
    await wait(250)
  }
  throw new Error(`DSHark window timeout: ${last}`)
}

async function waitAnyWindow(timeoutMs, predicate = () => true) {
  const deadline = Date.now() + timeoutMs
  let last = 'no exact DSHark window'
  while (Date.now() < deadline) {
    const owned = await windows().catch(error => { last = error.message; return [] })
    for (const window of owned) {
      try {
        const state = await snapshot(window)
        if (predicate(state, window)) return { window, state }
        last = uiDigest(state) || 'native window has no accessible content'
      } catch (error) { last = error.message }
    }
    await wait(500)
  }
  throw new Error(`relaunched DSHark window timeout: ${last}`)
}

async function updateInstallerFailure() {
  const setupText = []
  try {
    const visible = (await driver.listWindows({ onScreenOnly: true })).windows ?? []
    for (const window of visible) {
      if (!/DSHark|setup|install|uninstall/iu.test(window.title)) continue
      try { setupText.push(`${window.title} ${pageText(await snapshot(window))}`) } catch {}
    }
  } catch {}
  try { setupText.push(readFileSync(join(userData, 'logs', 'main.log'), 'utf8').slice(-64_000)) } catch {}
  const detail = setupText.join(' ')
  if (/failed to uninstall old application files\s*:\s*2/iu.test(detail) || /failed to uninstall old application files.{0,80}\b2\b/iu.test(detail)) {
    return 'Setup reported failed to uninstall old application files: 2'
  }
  return undefined
}

async function waitButton(pid, matcher, timeoutMs, context) {
  return await waitWindow(pid, timeoutMs, state => (state.elements ?? []).some(element => isButton(element) && matcher(labelOf(element))))
    .then(current => ({ ...current, button: current.state.elements.find(element => isButton(element) && matcher(labelOf(element))) }))
    .catch(error => { throw new Error(`${context}: ${error.message}`) })
}

async function click(window, button) {
  assert.ok(button?.elementToken, 'fresh CUA element token required')
  return await driver.click({
    target: sdk.ActionTarget.Window.new({ pid: Number(window.pid), windowId: window.windowId }),
    position: sdk.ClickPosition.Element.new({ elementToken: button.elementToken }),
    deliveryMode: sdk.InputDeliveryMode.Foreground,
  })
}

async function clickAndWait(pid, matcher, predicate, timeoutMs, context) {
  const current = await waitButton(pid, matcher, timeoutMs, context)
  let actionError
  try { await click(current.window, current.button) } catch (error) { actionError = error }
  try { return await waitWindow(pid, timeoutMs, predicate) }
  catch (error) { if (actionError) throw new Error(`${context} action and observation failed: ${actionError.message}; ${error.message}`); throw error }
}

async function openAbout(pid, requireBetaControl = false) {
  let current = await clickAndWait(pid, label => label === 'Settings & Profile',
    state => (state.elements ?? []).some(element => isButton(element) && labelOf(element) === 'Help & About'), 90_000,
    'open Settings & Profile')
  current = await clickAndWait(pid, label => label === 'Help & About',
    state => /Version\s+0\.0\.12(?:-beta\.[45])?/iu.test(state.treeMarkdown ?? '') || (state.elements ?? []).some(element => /Version\s+0\.0\.12/iu.test(textOf(element))),
    90_000, 'open Help & About')
  if (requireBetaControl) {
    const beta = (current.state.elements ?? []).filter(element => isButton(element) && labelOf(element) === 'Beta')
    assert.equal(beta.length, 1, `expected one Beta channel button after reveal: ${uiDigest(current.state)}`)
  }
  return current
}

function publicSafeSummary(config) {
  return JSON.stringify({ betaVersion: config.betaVersion, releaseCommit: config.releaseCommit, desktopRuntime: config.desktopRuntime })
}

async function main() {
  const initial = await waitWindow(initialPid, 180_000, hasSettings)
  const beforeConfig = JSON.parse(readFileSync(configPath, 'utf8'))
  assert.equal(beforeConfig.betaVersion, '0.0.12-beta.4', 'initial app is not installed Beta 4')
  assert.equal(beforeConfig.desktopRuntime, 'native', 'initial app is not the native desktop build')
  assert.equal(channel(), 'beta', 'synthetic app profile was not seeded with the existing Beta update channel')
  console.log(`LIVE:ui beta4-window pid=${initial.window.pid} title=DSHark config=${publicSafeSummary(beforeConfig)}`)
  const current = await openAbout(initialPid)
  console.log('LIVE:ui channel=beta source=synthetic-user-profile')
  assert.equal(channel(), 'beta', 'About was opened without the preselected Beta channel')
  let aboutWindow = current.window
  const downloadDeadline = Date.now() + 5 * 60_000
  let lastDigest = ''
  let updateButton
  let updateWindow
  while (Date.now() < downloadDeadline) {
    if (installedVersion() === '0.0.12-beta.5') throw new Error('Beta 5 files changed before Update now was clicked')
    let state
    try { state = await snapshot(aboutWindow) } catch {
      const fresh = await waitWindow(initialPid, 1500, isAboutPage).catch(() => undefined)
      if (fresh) { aboutWindow = fresh.window; state = fresh.state }
    }
    if (state) {
      const digest = uiDigest(state)
      if (digest !== lastDigest) {
        lastDigest = digest
        if (/update|downloading|version/iu.test(digest)) console.log(`LIVE:ui update-state ${digest}`)
      }
      const available = (state.elements ?? []).find(element => isButton(element) && /^Update now$/iu.test(labelOf(element)))
      if (available) { updateButton = available; updateWindow = aboutWindow; break }
      const errorState = pageText(state)
      if (/Could not check for updates|Update failed|Could not verify the update target/iu.test(errorState)) {
        console.log(`LIVE:ui update-error ${digest}`)
      }
    }
    const installerFailure = await updateInstallerFailure()
    if (installerFailure) throw new Error(installerFailure)
    await wait(1000)
  }
  assert.ok(updateButton, `Beta 5 did not reach the Update now state; last accessible UI=${lastDigest}`)
  const currentTree = await snapshot(updateWindow)
  const currentText = pageText(currentTree)
  assert.match(currentText, /0\.0\.12-beta\.5/iu, 'About does not show Beta 5 as the update target')
  const freshUpdateButton = (currentTree.elements ?? []).find(element => isButton(element) && /^Update now$/iu.test(labelOf(element)))
  assert.ok(freshUpdateButton, `Update now button disappeared before click: ${uiDigest(currentTree)}`)
  console.log('LIVE:ui target=0.0.12-beta.5 action=Update now')
  let updateAction
  try { updateAction = await click(updateWindow, freshUpdateButton) }
  catch (error) { console.log(`LIVE:ui update-now-result=window-transition (${String(error.message).slice(0, 160)})`) }
  console.log(`LIVE:ui update-now-action isError=${Boolean(updateAction?.isError)}`)
  const pidExitDeadline = Date.now() + 30_000
  while (Date.now() < pidExitDeadline && processRunning(initialPid)) await wait(500)
  if (!processRunning(initialPid)) {
    console.log('LIVE:ui beta4-pid=exited-within-30s')
  } else {
    let retryState
    try { retryState = await snapshot(updateWindow) } catch {}
    const retryButton = (retryState?.elements ?? []).find(element => isButton(element) && /^Update now$/iu.test(labelOf(element)))
    if (retryButton && /0\.0\.12-beta\.5/iu.test(pageText(retryState))) {
      console.log('LIVE:ui beta4-pid=still-running same-target-button=true action=fresh-retry')
      const retryAction = await click(updateWindow, retryButton)
      if (retryAction?.isError) throw new Error(`Fresh Update now retry failed: ${String(retryAction.error ?? retryAction.message ?? 'isError=true').slice(0, 160)}`)
      console.log(`LIVE:ui update-now-retry isError=${Boolean(retryAction?.isError)}`)
    } else {
      console.log('LIVE:ui beta4-pid=still-running same-target-button=false action=retry-skipped')
    }
  }

  const updateWaitMs = scenario.startsWith('long-temp') ? 5 * 60_000 : 8 * 60_000
  const updateDeadline = Date.now() + updateWaitMs
  while (Date.now() < updateDeadline && installedVersion() !== '0.0.12-beta.5') {
    const config = (() => { try { return JSON.parse(readFileSync(configPath, 'utf8')) } catch { return undefined } })()
    if (config?.betaVersion && config.betaVersion !== '0.0.12-beta.4') {
      console.log(`LIVE:ui release-config-transition=${publicSafeSummary(config)}`)
    }
    const installerFailure = await updateInstallerFailure()
    if (installerFailure) throw new Error(installerFailure)
    await wait(1000)
  }
  assert.equal(installedVersion(), '0.0.12-beta.5', `Update now did not install Beta 5; visible windows=${JSON.stringify((await driver.listWindows({ onScreenOnly: true })).windows?.filter(window => /DSHark|Setup|Uninstall/iu.test(window.title)).map(window => ({ pid: window.pid, title: window.title })) ?? [])}`)
  console.log(`LIVE:ui installed-after-update=${publicSafeSummary(JSON.parse(readFileSync(configPath, 'utf8')))}`)

  const relaunchedReady = state => hasSettings(state)
  let relaunched = await waitAnyWindow(90_000, relaunchedReady).catch(() => undefined)
  let relaunchMode = 'automatic'
  if (!relaunched) {
    relaunchMode = 'manual'
    console.log('LIVE:ui automatic-relaunch=not-observed action=launch-installed-beta5')
    spawn(exe, ['--force-renderer-accessibility=complete'], { stdio: 'ignore', windowsHide: false, detached: false })
    relaunched = await waitAnyWindow(120_000, relaunchedReady)
  }
  const updatedPid = Number(relaunched.window.pid)
  let afterAbout = await openAbout(updatedPid)
  const afterText = [afterAbout.state.treeMarkdown ?? '', ...(afterAbout.state.elements ?? []).map(textOf)].join(' ')
  assert.match(afterText, /Version\s+0\.0\.12-beta\.5/iu, 'reopened app does not show the installed Beta 5 version')
  assert.equal(channel(), 'beta', 'reopened app did not retain the Beta update channel')
  console.log(`LIVE:ui post-relaunch=verified mode=${relaunchMode} pid=${updatedPid} version=0.0.12-beta.5 channel=beta`)
}

try {
  await main()
} catch (error) {
  console.log(`LIVE:ui-failure scenario=${scenario} reason=${String(error?.message ?? error).replace(/[A-Za-z]:\\[^\r\n"<>|]{1,180}/gu, '<path>').slice(0, 500)}`)
  try {
    const visible = (await driver.listWindows({ onScreenOnly: true })).windows ?? []
    for (const window of visible.filter(item => /DSHark|Setup|Uninstall/iu.test(item.title)).slice(0, 20)) {
      console.log(`LIVE:visible-window pid=${window.pid} title=${String(window.title).slice(0, 120)}`)
      try { console.log(`LIVE:visible-ui ${uiDigest(await snapshot(window))}`) } catch {}
    }
  } catch {}
  process.exitCode = 1
} finally {
  try { await driver.shutdown() } catch {}
}
