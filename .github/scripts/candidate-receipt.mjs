import { createHash } from 'node:crypto'
import { createReadStream, readdirSync, lstatSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { execFileSync } from 'node:child_process'
const [installers,metadata,notes,inputs] = process.argv.slice(2)
const {VERSION:version,REVISION:revision,DSHARK_RELEASE_IMAGE:image,GITHUB_SHA:workflow,GITHUB_RUN_ID:run} = process.env
const digest = async file => { const h=createHash('sha256');for await(const chunk of createReadStream(file))h.update(chunk);return h.digest('hex') }
try {
  const sourceTree=execFileSync('git',['-C','source','rev-parse','HEAD^{tree}'],{encoding:'utf8',stdio:['ignore','pipe','pipe']}).trim()
  if(!/^\d+\.\d+\.\d+$/.test(version)||!/^\d+$/.test(run)||![revision,workflow,sourceTree].every(x=>/^[a-f0-9]{40}$/.test(x))||!/^ghcr\.io\/c47-dev\/dshark@sha256:[a-f0-9]{64}$/.test(image))throw Error()
  const imageSources = Object.fromEntries(['amd64','arm64'].map(arch => {
    const receipt = readFileSync(join(inputs,'image-receipt-'+arch,arch+'.txt'),'utf8').trim()
    if (!/^ghcr\.io\/c47-dev\/dshark@sha256:[a-f0-9]{64}$/.test(receipt)) throw Error()
    return [arch,receipt]
  }))
  if (imageSources.amd64 === imageSources.arm64) throw Error()
  const files=[]
  for(const dir of [installers,metadata])for(const name of readdirSync(dir).sort()){
    const file=join(dir,name);const stat=lstatSync(file);if(!stat.isFile()||stat.size===0||files.some(f=>f.name===name))throw Error()
    files.push({name,bytes:stat.size,sha256:await digest(file)})
  }
  files.push({name:'notes.md',bytes:lstatSync(notes).size,sha256:await digest(notes)})
  writeFileSync('candidate.json',JSON.stringify({schema:1,version,revision,sourceTree,workflow,run,image,imageSources,files},null,2)+'\n',{flag:'wx'})
  console.log('CANDIDATE_RECEIPT_PASS')
}catch{console.error('CANDIDATE_RECEIPT_BLOCKED');process.exitCode=1}
