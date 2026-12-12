// Check updater metadata against the exact installer before either is uploaded.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { createReadStream, readFileSync, statSync } from 'node:fs'
import { basename, resolve } from 'node:path'
import { createRequire } from 'node:module'

try {
  const [metadata, version, ...installers] = process.argv.slice(2)
  const { parse } = createRequire(resolve('source/app/package.json'))('yaml')
  const feed = parse(readFileSync(metadata, 'utf8'))
  assert.equal(feed.version, version)
  assert.ok(installers.some(installer => basename(installer) === feed.path))
  assert.deepEqual(feed.files.map(file => file.url).sort(), installers.map(file => basename(file)).sort())
  for (const installer of installers) {
    const entry = feed.files.find(file => file.url === basename(installer))
    const hash = createHash('sha512')
    for await (const chunk of createReadStream(installer)) hash.update(chunk)
    const digest = hash.digest('base64')
    assert.equal(entry.sha512, digest)
    assert.equal(entry.size, statSync(installer).size)
    if (entry.url === feed.path) assert.equal(feed.sha512, digest)
  }
  console.log('UPDATE_FEED_PASS')
} catch {
  console.error('UPDATE_FEED_BLOCKED')
  process.exitCode = 1
}
