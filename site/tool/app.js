import { $, fileInput, download, notify } from './ui.js'
import {
  makeShot,
  demo,
  draft,
  time,
  pad,
  timeline,
  current,
  check,
  clamp,
  duration,
  maxTime,
  maxShots,
  round,
  readable,
  srt,
  unverified,
} from './story.js'
import { renderer } from './render.js'
import { contents, narration, illustration, pageImage } from './input.js'

const draw = renderer($('preview'))
let shots,
  track,
  pdf,
  voice,
  selection = 0,
  position = 0
let playing = false,
  raf,
  started,
  ctx,
  speaker,
  task
const shot = () => shots[selection]
const total = () => track.at(-1).end
const feedback = (info) => {
  $('feedback').textContent = info
}
const fields = ['title', 'caption', 'seconds', 'mode', 'transition', 'motif', 'evidence']
const fileName = () => shots[0].title.trim().slice(0, 56) || 'explainer'
const playIcon = 'M5 2 18 10 5 18Z'
const pauseIcon = 'M4 3h4v14H4zM12 3h4v14h-4z'
function stop() {
  playing = false
  cancelAnimationFrame(raf)
  if (speaker) {
    speaker.stop()
    speaker.disconnect()
    speaker = null
  }
  $('play').setAttribute('aria-label', '播放')
  $('play').querySelector('path').setAttribute('d', playIcon)
}
function display(t) {
  position = clamp(t, 0, total())
  const { i } = current(track, position)
  if (selection !== i) {
    selection = i
    inspect()
  }
  $('scrub').value = position
  $('clock').textContent = time(position)
  draw(track, position)
}
function advance() {
  display((performance.now() - started) / 1000)
  if (position >= total()) stop()
  else raf = requestAnimationFrame(advance)
}
function play() {
  if (playing) {
    stop()
    return
  }
  if (position >= total()) display(0)
  if (voice && position < voice.buffer.duration) {
    ctx ||= new AudioContext()
    if (ctx.state === 'suspended') ctx.resume().catch(() => notify('浏览器阻止了声音播放。'))
    speaker = ctx.createBufferSource()
    speaker.buffer = voice.buffer
    speaker.connect(ctx.destination)
    speaker.start(0, position)
  }
  playing = true
  started = performance.now() - position * 1000
  $('play').setAttribute('aria-label', '暂停')
  $('play').querySelector('path').setAttribute('d', pauseIcon)
  advance()
}
$('play').onclick = $('preview').onclick = play
$('scrub').oninput = () => {
  stop()
  display(Number($('scrub').value))
}
document.addEventListener('keydown', (event) => {
  if (
    event.code !== 'Space' ||
    event.repeat ||
    task ||
    event.target.matches('input,button,textarea,select,summary,a')
  )
    return
  event.preventDefault()
  play()
})
document.addEventListener('visibilitychange', () => {
  if (document.hidden) stop()
})

function signs() {
  const s = shot()
  $('motif').disabled = !!s.file
  $('imageInfo').textContent = s.file ? s.file.name : 'PNG / JPG / WebP'
  $('removeImage').hidden = !s.file
  $('pdfPage').hidden = !pdf
  $('previous').disabled = !selection
  $('next').disabled = selection === shots.length - 1
  $('delete').disabled = shots.length === 1
  $('add').disabled = shots.length >= maxShots || duration(shots) >= maxTime - 1
  $('transition').disabled = !selection
  const suggested = readable(s.caption)
  $('pace').textContent = s.caption
    ? '建议 ' + suggested.toFixed(1) + ' 秒' + (suggested > s.seconds + 0.5 ? ' · 偏快' : '')
    : '无字幕'
  $('pace').classList.toggle('warn', !!s.caption && suggested > s.seconds + 0.5)
  const unmatched = unverified(s)
  $('hint').textContent = unmatched.length
    ? ' · 待核数字 ' + unmatched.join('、')
    : s.evidence
      ? ' · 有出处'
      : ' · 无摘录'
  $('hint').classList.toggle('warn', unmatched.length > 0)
  $('removeAudio').hidden = !voice
  if (voice) {
    const length = voice.buffer.duration
    $('audioInfo').textContent =
      voice.file.name +
      ' · ' +
      length.toFixed(1) +
      ' 秒' +
      (length > total() + 0.05 ? '，将截断' : length < total() - 0.05 ? '，末尾留静音' : '')
  } else $('audioInfo').textContent = '无音轨'
}
function inspect() {
  for (const id of fields) $(id).value = shot()[id]
  $('choosePage').hidden = true
  $('current').textContent = '镜头 ' + pad(selection + 1)
  signs()
  const rail = $('clips')
  for (const [i, item] of [...rail.children].entries()) item.setAttribute('aria-pressed', selection === i)
  const btn = rail.children[selection]
  if (btn) {
    const x = btn.getBoundingClientRect().x - rail.getBoundingClientRect().x
    if (x < 0 || x + btn.offsetWidth > rail.clientWidth)
      rail.scrollLeft += x - (rail.clientWidth - btn.offsetWidth) / 2
  }
}
function clips() {
  const rail = $('clips')
  if (rail.children.length !== shots.length) {
    rail.replaceChildren(
      ...shots.map((s, i) => {
        const btn = document.createElement('button')
        const timing = document.createElement('span')
        timing.className = 'mono'
        timing.append(document.createElement('span'), document.createElement('span'))
        const title = document.createElement('span')
        title.className = 'label'
        btn.append(timing, title)
        btn.onclick = () => {
          stop()
          jump(i)
        }
        return btn
      }),
    )
  }
  for (const [i, s] of shots.entries()) {
    const btn = rail.children[i]
    btn.className = s.mode
    btn.style.flex = s.seconds + ' 0 0'
    btn.firstChild.firstChild.textContent = pad(i + 1)
    btn.firstChild.lastChild.textContent = s.seconds.toFixed(1) + ' s'
    btn.lastChild.textContent = s.title || '无标题'
    btn.title = time(track[i].start) + '  ' + s.title
  }
  $('count').textContent = pad(shots.length)
  $('total').textContent = time(total())
  $('scrub').max = total()
}
function jump(i) {
  selection = i
  inspect()
  display(track[i].start + Math.min(1.1, shot().seconds * 0.52))
}
function refresh(i = selection) {
  stop()
  track = timeline(shots)
  clips()
  jump(i)
}
function change(key, value) {
  stop()
  const s = shot()
  if (key === 'seconds') {
    const max = round(Math.min(30, maxTime - duration(shots) + s.seconds))
    value = round(clamp(value, 1, max))
    $('seconds').value = value
  }
  s[key] = value
  track = timeline(shots)
  clips()
  signs()
  display(track[selection].start + Math.min(1.15, s.seconds * 0.52))
}
for (const key of fields) {
  const input = $(key)
  input.onfocus = stop
  if (key === 'seconds') input.onchange = () => change(key, input.valueAsNumber || shot().seconds)
  else input.oninput = () => change(key, input.value)
}
$('auto').onclick = () => change('seconds', readable(shot().caption))
function move(delta) {
  const i = selection + delta
  if (!shots[i]) return
  shots.splice(i, 0, shots.splice(selection, 1)[0])
  refresh(i)
}
$('previous').onclick = () => move(-1)
$('next').onclick = () => move(1)
$('delete').onclick = () => {
  if (shots.length <= 1) return
  shot().bitmap?.close()
  shots.splice(selection, 1)
  refresh(Math.min(selection, shots.length - 1))
}
$('add').onclick = () => {
  const s = makeShot(selection + 1, '新镜头')
  s.seconds = round(Math.min(5, maxTime - total()))
  shots.splice(selection + 1, 0, s)
  refresh(selection + 1)
  $('title').select()
}
function reset(next, audio, sourcePDF) {
  stop()
  for (const old of shots || []) old.bitmap?.close()
  shots = next
  voice = audio
  pdf = sourcePDF
  $('script').hidden = true
  $('paste').setAttribute('aria-expanded', 'false')
  $('name').value = $('copy').value = ''
  $('page').value = '1'
  $('sourceInfo').textContent = '按原句切分，不补写结论。生成后会替换当前分镜。'
  pendingPDF = null
  refresh(0)
  display(0)
}

function lock(job) {
  task = job
  for (const selector of ['.toolbar', '#work', '#script']) document.querySelector(selector).inert = !!job
  if (job) stop()
  else $('progress').hidden = true
}
async function action(fn) {
  if (task) return
  const job = new AbortController()
  lock(job)
  try {
    await fn(job.signal)
  } catch (error) {
    if (job.signal.aborted) feedback('已取消，时间线保持不变。')
    else {
      feedback(error.message || '操作未完成，请重试。')
      notify($('feedback').textContent)
    }
  } finally {
    if (task === job) lock(null)
  }
}
$('cancel').onclick = () => task?.abort()
function progress(text, value = 0) {
  $('progress').hidden = false
  $('progressText').textContent = text
  $('bar').value = value
}

let pendingPDF
function script(open) {
  stop()
  $('script').hidden = !open
  $('paste').setAttribute('aria-expanded', open)
  if (open) $('copy').focus({ preventScroll: true })
}
$('paste').onclick = () => script($('script').hidden)
$('close').onclick = () => script(false)
$('generate').onclick = () => {
  try {
    const { shots: next, limited } = draft($('name').value, $('copy').value)
    check(next)
    reset(next, null, pendingPDF)
    feedback(
      '已生成 ' +
        next.length +
        ' 个镜头。' +
        (limited ? '达到时长或镜头上限，仅保留前段，请复核。' : '请逐镜核对摘录、标题与时长。'),
    )
  } catch (error) {
    notify(error.message)
  }
}
$('demo').onclick = () => {
  reset(demo())
  feedback('已载入示例讲稿。选择镜头或拖动进度条即可编辑。')
}
fileInput(
  'paper',
  (file) =>
    action(async () => {
      if (/\.zip$/i.test(file.name)) {
        feedback('正在检查工程和本地素材…')
        const { unpack } = await import('./project.js')
        const data = await unpack(file)
        const next = data.shots
        try {
          for (const s of next) if (s.file) Object.assign(s, await illustration(s.file))
          const audio = data.voice ? await narration(data.voice) : null
          reset(next, audio)
          $('quality').value = data.quality
          feedback('时间线与工程素材已恢复。')
        } catch (err) {
          for (const s of next) s.bitmap?.close()
          throw err
        }
      } else {
        feedback('读取本地资料…')
        const data = await contents(file)
        pendingPDF = data.pdf
        $('name').value = data.title.slice(0, 140)
        $('copy').value = data.text.slice(0, 24000)
        $('sourceInfo').textContent =
          data.note +
          ' · ' +
          (data.text.length > 24000 ? '仅显示前 24000 字。' : '') +
          '按原句切分，生成后会替换当前分镜。'
        feedback('已读取 ' + data.note + '。请先核对文字，再点击「生成分镜」。')
        script(true)
      }
    }),
  'work',
)
async function insert(file) {
  const img = await illustration(file)
  shot().bitmap?.close()
  Object.assign(shot(), img)
  refresh()
  feedback('图片按原始比例完整放置。工程保留原始图片文件。')
}
fileInput('image', (file) => action(() => insert(file)))
$('pdfPage').onclick = () => {
  $('choosePage').hidden = !$('choosePage').hidden
}
$('usePage').onclick = () => action(async () => insert(await pageImage(pdf, $('page').valueAsNumber)))
$('removeImage').onclick = () => {
  shot().bitmap?.close()
  delete shot().file
  delete shot().bitmap
  refresh()
}
fileInput('voice', (file) =>
  action(async () => {
    voice = await narration(file)
    signs()
    feedback('已加入整段旁白，从影片起点播放。请试听并调整分镜时长。')
  }),
)
$('removeAudio').onclick = () => {
  stop()
  voice = null
  signs()
  feedback('已移除音轨。')
}

$('captions').onclick = () => {
  const data = srt(track)
  if (data) download(fileName() + '.srt', data, 'application/x-subrip;charset=utf-8')
  else notify('没有可导出的字幕。')
}
$('project').onclick = () =>
  action(async () => {
    const { project } = await import('./project.js')
    feedback('正在打包时间线和素材…')
    const zip = await project(shots, voice?.file, $('quality').value)
    download(fileName() + '.zip', zip, 'application/zip')
    feedback('已打包工程。下次可直接导入这个 ZIP。')
  })
$('still').onclick = () =>
  action(async () => {
    const { poster } = await import('./project.js')
    download(fileName() + '-' + pad(selection + 1) + '.png', await poster(track, position))
  })

async function encode(options, signal) {
  if (!window.Worker || !window.OffscreenCanvas) return { fallback: true }
  const worker = new Worker(new URL('./encode.js', import.meta.url), { type: 'module' })
  try {
    const channels = voice
      ? Array.from({ length: voice.buffer.numberOfChannels }, (_, i) =>
          voice.buffer.getChannelData(i).slice(0, Math.round(total() * 48000)),
        )
      : null
    return await new Promise((resolve, reject) => {
      signal.addEventListener('abort', () => reject(signal.reason), { once: true })
      worker.onerror = () => reject(Error('视频组件加载失败，请检查连接后重试。'))
      worker.onmessage = ({ data }) => {
        if (data.error) reject(Error(data.error))
        else if (data.progress !== undefined)
          progress(
            '正在编码 ' + data.ext.toUpperCase() + ' · ' + Math.round(data.progress * 100) + '%',
            data.progress,
          )
        else resolve(data)
      }
      worker.postMessage(
        { ...options, shots: shots.map(({ file, ...s }) => s), channels },
        channels?.map((c) => c.buffer) || [],
      )
    })
  } finally {
    worker.terminate()
  }
}
$('export').onclick = () =>
  action(async (signal) => {
    check(shots)
    const [height, fps] = $('quality').value.split('-').map(Number)
    const width = (height * 16) / 9
    progress('检查浏览器编码能力…')
    let data = await encode({ width, height, fps }, signal)
    let live = false
    if (data.fallback) {
      live = true
      const { record } = await import('./recorder.js')
      data = await record(track, width, height, fps, voice?.buffer, signal, (n) =>
        progress('兼容录制 · 请保持本页可见 · ' + Math.round(n * 100) + '%', n),
      )
    }
    signal.throwIfAborted()
    download(fileName() + '.' + data.ext, data.buffer, 'video/' + data.ext)
    feedback(
      '已导出 ' +
        data.ext.toUpperCase() +
        ' · ' +
        width +
        ' × ' +
        height +
        ' · ' +
        (live ? '实时录制' : data.frames + ' 帧') +
        ' · ' +
        (voice ? '含旁白' : '无音轨') +
        '。',
    )
  })
reset(demo())
