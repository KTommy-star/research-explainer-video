import { zipSync, strToU8, unzipSync, strFromU8 } from './vendor/zip.js'
import { timeline, srt, check, pad, unverified } from './story.js'
import { renderer } from './render.js'

const formats = {
  'image/png': 'png',
  'image/jpeg': 'jpg',
  'image/webp': 'webp',
  'audio/wav': 'wav',
  'audio/x-wav': 'wav',
  'audio/mpeg': 'mp3',
  'audio/mp4': 'm4a',
  'audio/x-m4a': 'm4a',
  'audio/ogg': 'ogg',
  'audio/webm': 'webm',
}
const json = (data) => strToU8(JSON.stringify(data, null, 2) + '\n')
const raw = (file) => file.arrayBuffer().then((buffer) => new Uint8Array(buffer))

export function poster(track, t) {
  const canvas = document.createElement('canvas')
  canvas.width = 1920
  canvas.height = 1080
  renderer(canvas)(track, t)
  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(Error('封面生成失败。'))), 'image/png'),
  )
}

export function storyboard(track, fps) {
  const meta = {
    title: track[0].title,
    width: 1920,
    height: 1080,
    fps,
    duration: track.at(-1).end,
    brand: '',
    brandSub: '',
  }
  const audio = {
    bed: 'none',
    sfx: [],
    narration: track
      .filter((s) => s.caption.trim())
      .map((s) => ({
        start: s.start,
        file: 'audio/narr_' + pad(s.i + 1) + '.wav',
        text: s.caption,
      })),
  }
  const scenes = track.map(({ i, start, end, title, transition, mode, motif, caption, image }) => {
    const type = i === 0 ? 'hero' : 'chapter'
    const phase = { at: 0, title: [{ t: title }] }
    if (i > 0) phase.subtitle = caption
    else phase.footnote = caption
    return {
      id: 's' + pad(i + 1) + '-' + type,
      type,
      start,
      end,
      mode,
      trans: i ? transition : 'cut',
      chrome: i !== 0,
      chapter: pad(i + 1) + ' / ' + pad(track.length),
      art: image || 'builtin:motif:' + motif,
      phases: [phase],
    }
  })
  return { meta, audio, scenes }
}

export async function project(shots, voice, quality) {
  check(shots)
  const files = {}
  const saved = []
  let bytes = 0
  async function add(file, path) {
    if (!file) return
    bytes += file.size
    if (bytes > 78 * 1024 ** 2) throw Error('工程素材超过 78 MB。请缩小图片或旁白。')
    const ext = formats[file.type]
    if (!ext) throw Error('素材格式不支持打包。')
    const name = path + '.' + ext
    files[name] = await raw(file)
    return name
  }
  for (const [i, s] of shots.entries()) {
    const { file, bitmap, ...shot } = s
    shot.image = await add(file, 'assets/image-' + pad(i + 1))
    saved.push(shot)
  }
  const voicePath = await add(voice, 'audio/voice')
  const fps = Number(quality.split('-')[1])
  const track = timeline(saved)
  const cli = storyboard(track, fps)
  files['editor.json'] = json({ version: 1, quality, shots: saved, voice: voicePath })
  files['storyboard.json'] = json(cli)
  files['captions.srt'] = strToU8(srt(track))
  files['script.txt'] = strToU8(
    track.map((s) => pad(s.i + 1) + '  ' + s.title + '\n' + s.caption).join('\n\n'),
  )
  files['evidence-ledger.json'] = json({
    _note: 'Unreviewed source excerpts. Verify context, units and values before entering confirmed claims.',
    claims: [],
    review: track.map((s) => ({
      scene: cli.scenes[s.i].id,
      excerpt: s.evidence,
      unmatchedNumbers: unverified(s),
    })),
  })
  files['poster.png'] = await raw(await poster(timeline(shots), Math.min(shots[0].seconds / 2, 2)))
  files['README.txt'] = strToU8(
    [
      '导入整个 ZIP 可恢复网页版时间线，原始资料未打包。分享时请核对所有摘录、图片和声音。',
      'storyboard.json 是本地 Skill 的编辑起点。网页版与命令行版的版式和动画有所不同。',
      '使用本地版前请按 SKILL.md 校对分镜、原图安全区、阅读节奏和 evidence-ledger.json。',
      '旁白文字保留在 audio.narration 中。' +
        (voicePath ? '已选的整段音轨保存在 ' + voicePath + '，可在本地渲染时单独指定。' : '没有添加音轨。'),
    ].join('\n'),
  )
  // The web importer accepts only stored entries. Media is already compressed.
  return zipSync(files, { level: 0 })
}

export async function unpack(file) {
  if (file.size > 90 * 1024 ** 2) throw Error('工程超过 90 MB，请使用本工具保存的 ZIP。')
  let files, editor
  try {
    let total = 0
    files = unzipSync(await raw(file), {
      filter: (entry) => {
        if (
          !/^(editor\.json|assets\/image-\d\d\.(?:png|jpg|webp)|audio\/voice\.(?:m4a|mp3|wav|webm|ogg))$/.test(
            entry.name,
          )
        )
          return false
        total += entry.originalSize
        if (
          entry.compression !== 0 ||
          entry.size !== entry.originalSize ||
          total > 80 * 1024 ** 2 ||
          (entry.name === 'editor.json' && entry.originalSize > 512000)
        )
          throw Error()
        return true
      },
    })
    editor = JSON.parse(strFromU8(files['editor.json']))
    if (editor.version !== 1 || !['720-30', '1080-30', '1080-60'].includes(editor.quality)) throw Error()
  } catch {
    throw Error('无法载入，请选择由本工具下载的原始工程 ZIP。')
  }
  check(editor.shots)
  function read(path, base) {
    if (!path) return
    if (
      typeof path !== 'string' ||
      path.slice(0, path.lastIndexOf('.')) !== base ||
      !Object.hasOwn(files, path)
    )
      throw Error('工程缺少对应的媒体文件。')
    const type = Object.keys(formats).find((m) => formats[m] === path.split('.').at(-1))
    return new File([files[path]], path.split('/').at(-1), { type })
  }
  const shots = editor.shots.map(
    ({ title, caption, seconds, mode, transition, motif, evidence, image }, i) => ({
      title,
      caption,
      seconds,
      mode,
      transition,
      motif,
      evidence,
      file: read(image, 'assets/image-' + pad(i + 1)),
    }),
  )
  return { quality: editor.quality, shots, voice: read(editor.voice, 'audio/voice') }
}
