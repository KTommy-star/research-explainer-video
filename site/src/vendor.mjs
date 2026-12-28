// Build only the runtime modules this page uses. No CDN or visitors' files at build time.
import { cpSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { build } from 'esbuild'

process.chdir(fileURLToPath(new URL('.', import.meta.url)))
const out = '../tool/vendor'
mkdirSync(out, { recursive: true })
const packages = new Set()
const copy = (pkg, file, name = file.split('/').pop()) => {
  packages.add(pkg)
  cpSync('node_modules/' + pkg + '/' + file, out + '/' + name, { recursive: true })
}

async function bundle(file, contents) {
  const result = await build({
    stdin: { contents, resolveDir: process.cwd() },
    outfile: out + '/' + file,
    bundle: true,
    format: 'esm',
    platform: 'browser',
    target: 'es2022',
    minify: true,
    metafile: true,
    legalComments: 'inline',
  })
  for (const source of Object.keys(result.metafile.inputs)) {
    const pkg = source.match(/^node_modules\/((?:@[^/]+\/)?[^/]+)/)?.[1]
    if (pkg) packages.add(pkg)
  }
}

for (const file of ['build/pdf.min.mjs', 'build/pdf.worker.min.mjs', 'cmaps', 'standard_fonts', 'wasm']) {
  copy('pdfjs-dist', file)
}
await bundle('zip.js', "export { zipSync, strToU8, unzipSync, strFromU8 } from 'fflate'")
await bundle(
  'media.js',
  "export { Output, BufferTarget, Mp4OutputFormat, WebMOutputFormat, CanvasSource, AudioSampleSource, AudioSample, canEncodeVideo, canEncodeAudio } from 'mediabunny'",
)

const notices = []
for (const pkg of [...packages].sort()) {
  const base = 'node_modules/' + pkg + '/'
  const info = JSON.parse(readFileSync(base + 'package.json'))
  const header = pkg + ' ' + info.version + ' · ' + info.license + ' · https://www.npmjs.com/package/' + pkg
  const licenses = readdirSync(base).filter((f) => /^(license|copying|notice)(\.|$)/i.test(f))
  notices.push([header, ...licenses.map((f) => readFileSync(base + f, 'utf8'))].join('\n'))
}
writeFileSync(out + '/licenses.txt', notices.join('\n\n'))
