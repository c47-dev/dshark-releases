// Rebuild the disposable fixture's archive index along with its unpacked
// contents. Keep all data for every retained entry byte-for-byte identical.
const asar = require('node:module').createRequire(process.argv[2])('@electron/asar')
const {Readable} = require('node:stream')
const {join,relative,resolve,isAbsolute} = require('node:path')
const {renameSync} = require('node:fs')
async function main() {
  const resources = join(process.argv[3], 'resources')
  const old = join(resources, 'app.asar')
  const staged = join(resources, 'new.asar')
  const skip = 'node_modules/@deepseek-ai/libreoffice-kit/node_modules/@deepseek-ai/libreoffice-kit-win32-x64'
  const streams=[]
  for(const entry of asar.listPackage(old)) {
    let path = entry.replaceAll('\\','/').replace(/^\//,'')
    if(path===skip || path.startsWith(skip+'/')) continue
    if(isAbsolute(path)||path.split('/').includes('..')) throw Error('unexpected archive path')
    path = require('node:path').normalize(path)
    const info=asar.statFile(old,path,false)
    if(info.link) throw Error('unexpected link')
    streams.push({path,type: info.files ? 'directory':'file',unpacked:!!info.unpacked,
      stat:{size:info.size,mode:info.executable?0o755:0o644},
      streamGenerator:()=>Readable.from([asar.extractFile(old,path)])})
  }
  const out=await asar.createPackageFromStreams(staged,streams)
  await require('node:stream/promises').finished(out)
  for(const {path,type} of streams) {
    if(type==='file'&&!asar.extractFile(old,path).equals(asar.extractFile(staged,path))) throw Error('changed bytes '+path)
  }
  console.log('Repacked archive with',streams.length,'retained entries')
  asar.uncacheAll()
  for(const ext of ['','.unpacked']) {
    renameSync(old+ext,join(process.argv[4],'original.asar'+ext))
    renameSync(staged+ext,old+ext)
  }
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
