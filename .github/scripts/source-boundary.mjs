import { appendFileSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync } from 'node:fs'
import { execFileSync, spawnSync } from 'node:child_process'
import { isAbsolute, join, relative, resolve } from 'node:path'
const root = resolve(process.argv[2] ?? '')
const expected = JSON.parse(readFileSync(new URL('./release-inputs.json', import.meta.url), 'utf8'))
const git = (...args) => execFileSync('git', ['-C', root, ...args], { encoding: 'utf8', stdio: ['ignore','pipe','pipe'] })
const allowed = file => expected.some(prefix => file === prefix || file.startsWith(prefix + '/'))
try {
  if (git('rev-parse','HEAD').trim() !== process.env.REVISION || git('status','--porcelain','--untracked-files=no').trim()) throw Error()
  const input = JSON.parse(readFileSync(join(root,'scripts/release-inputs.json'),'utf8'))
  if (JSON.stringify(input) !== JSON.stringify(expected)) throw Error()
  const tracked = new Set(git('ls-files','-z').split('\0').filter(Boolean).filter(allowed))
  // Pinned checkout uses sparse checkout with blob:none. Verify no excluded blob
  // is present in the local object database (tree names/commit metadata only).
  const admittedBlobs = new Set()
  for (const entry of git('ls-tree','-r','-z','HEAD').split('\0').filter(Boolean)) {
    const tab=entry.indexOf('\t'), [mode,kind,hash]=entry.slice(0,tab).split(' ')
    if (allowed(entry.slice(tab+1))) {
      if (kind!=='blob' || mode==='160000') throw Error()
      admittedBlobs.add(hash)
    }
  }
  for (const line of git('cat-file','--batch-all-objects','--batch-check=%(objectname) %(objecttype)').trim().split('\n')) {
    const [hash,kind]=line.trim().split(' ')
    if(kind==='blob'&&!admittedBlobs.has(hash))throw Error()
  }
  const auth = spawnSync('git',['-C',root,'config','--local','--name-only','--get-regexp','(extraheader|credential)'],{stdio:'ignore'})
  if(auth.status!==1)throw Error()
  const canonical = realpathSync(root)
  const scan = dir => {
    for (const name of readdirSync(dir)) {
      const path = join(dir,name), file = relative(root,path).replaceAll('\\','/')
      if (file === '.git') continue
      const info = lstatSync(path)
      if (info.isDirectory()) scan(path)
      else {
        if (!tracked.delete(file)) throw Error()
        const relativeTarget = relative(canonical,realpathSync(path))
        if (isAbsolute(relativeTarget) || relativeTarget === '..' || relativeTarget.startsWith('../') || relativeTarget.startsWith('..\\')) throw Error()
      }
    }
  }
  scan(root)
  if (tracked.size) throw Error()
  // Only machine credentials in explicit steps; user/provider authentication is never a build input.
  const names = Object.keys(process.env)
  if (names.some(name => /^(?:OPENAI|ANTHROPIC|DEEPSEEK|GOOGLE|GEMINI|QWEN|DASHSCOPE|OPENROUTER|MINIMAX|ZHIPU|KIMI|CODEX|CLAUDE|DSHARK)_(?:API_KEY|TOKEN|ACCESS_TOKEN|REFRESH_TOKEN|CLIENT_SECRET|PASSWORD)$/i.test(name) && process.env[name])) throw Error()
  const home = mkdtempSync(join(process.env.RUNNER_TEMP,'dshark-clean-'))
  const env = { HOME:home, USERPROFILE:home, APPDATA:join(home,'appdata'), LOCALAPPDATA:join(home,'localappdata'), XDG_CONFIG_HOME:join(home,'config'), XDG_CACHE_HOME:join(home,'cache'), CODEX_HOME:join(home,'codex'), DSH_HOME:join(home,'dsh'), npm_config_userconfig:join(home,'npmrc'), npm_config_cache:join(home,'npm-cache') }
  for (const [key, value] of Object.entries(env)) if (key !== 'npm_config_userconfig') mkdirSync(value,{recursive:true})
  // Git status can consult an excluded .gitignore in the sparse index.
  appendFileSync(process.env.GITHUB_ENV,'GIT_NO_LAZY_FETCH=1\n'+Object.entries(env).map(([key,value])=>`${key}=${value}\n`).join(''))
  console.log('SOURCE_BOUNDARY_PASS')
} catch { console.error('SOURCE_BOUNDARY_BLOCKED'); process.exitCode=1 }
