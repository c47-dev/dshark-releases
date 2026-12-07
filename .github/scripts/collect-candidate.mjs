import { mkdirSync, readdirSync, copyFileSync, lstatSync } from 'node:fs'
import { join } from 'node:path'
const [root,out] = process.argv.slice(2)
const {VERSION:version,REVISION:revision} = process.env
const targets = [['windows-2025','win32','x64'], ['macos-26','darwin','arm64'], ['ubuntu-24.04','linux','x64']]
try {
  const { verifyNativeArtifactManifest } = await import('../../source/app/scripts/native-artifact-manifest.mjs')
  const expected = targets.map(([runner]) => 'installers-'+runner).concat(['updates-windows-2025','updates-ubuntu-24.04','image-receipt-amd64','image-receipt-arm64']).sort()
  if (JSON.stringify(readdirSync(root).sort()) !== JSON.stringify(expected)) throw Error()
  mkdirSync(out)
  for (const [runner,platform,arch] of targets) {
    const dir = join(root,'installers-'+runner)
    const manifest = await verifyNativeArtifactManifest(dir,{version,revision,platform,arch})
    for (const f of manifest.files) copyFileSync(join(dir,f.name),join(out,f.name))
  }
  for (const [runner,files] of [['windows-2025',[`DSHark-${version}-win-x64.exe.blockmap`,'latest.yml']],['ubuntu-24.04',['latest-linux.yml']]]) {
    const dir=join(root,'updates-'+runner)
    if(JSON.stringify(readdirSync(dir).sort())!==JSON.stringify(files.sort()))throw Error()
    for(const file of files){const stat=lstatSync(join(dir,file));if(!stat.isFile()||stat.size===0)throw Error();copyFileSync(join(dir,file),join(out,file))}
  }
  console.log('CANDIDATE_ASSETS_PASS')
} catch { console.error('CANDIDATE_ASSETS_BLOCKED');process.exitCode=1 }
