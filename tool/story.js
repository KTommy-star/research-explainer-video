// Times are quantized to tenths of a second, so a cut always falls on a
// frame at both 30 and 60 fps. The same cue table drives playback and SRT.
export const motifs = ['lens', 'flow', 'stack', 'grid', 'branch']
export const transitions = ['cut', 'curtain', 'whip']
export const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n))
export const pad = (n) => String(n).padStart(2, '0')
export const round = (n) => Math.round(n * 10) / 10
export const duration = (shots) => round(shots.reduce((sum, s) => sum + s.seconds, 0))
export const maxShots = 24
export const maxTime = 180
export function readable(text) {
  const chars = (text.match(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu) || []).length
  const words = (
    text.replace(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/gu, ' ').match(/[\p{L}\p{N}]+/gu) ||
    []
  ).length
  return clamp(round(chars / 4.5 + words / 2.45 + 0.65), 2.5, 30)
}
export function makeShot(i, title = '', caption = '', evidence = caption) {
  return {
    title,
    caption,
    evidence,
    seconds: readable(caption),
    motif: motifs[i % motifs.length],
    transition: i === 0 ? 'cut' : i % 2 ? 'curtain' : 'whip',
    mode: i % 3 === 1 ? 'light' : 'dark',
  }
}
export function demo() {
  return [
    ['从光线到照片', '按下快门的瞬间，相机是怎样把眼前的光变成图像的？', 'lens'],
    ['汇聚光线', '透镜改变光线的方向，在传感器表面形成图像。', 'flow'],
    ['记录明暗', '传感器由许多感光单元组成。每个单元把接收到的光转换成电信号。', 'grid'],
    ['还原色彩', '在使用彩色滤光阵列的相机里，处理器会结合相邻单元的信号估计颜色。', 'branch'],
    ['生成照片', '最后，图像经过处理和编码，成为一张可以保存、分享的照片。', 'stack'],
  ].map(([title, caption, motif], i) => ({ ...makeShot(i, title, caption, '示例讲稿 · ' + caption), motif }))
}
export function time(t, subtitle = false) {
  const v = Math.round(t * (subtitle ? 1000 : 10))
  const seconds = Math.floor(v / (subtitle ? 1000 : 10))
  return (
    (subtitle ? '00:' : '') +
    pad(Math.floor(seconds / 60)) +
    ':' +
    pad(seconds % 60) +
    (subtitle ? ',' + String(v % 1000).padStart(3, '0') : '.' + (v % 10))
  )
}
function splitLong(text, limit = 84) {
  const parts = []
  // Each CJK character takes roughly twice the space of a Latin character.
  let rest = text.trim()
  while (rest) {
    let w = 0,
      i = 0,
      space = 0,
      punct = 0
    for (const ch of rest) {
      w += ch.charCodeAt(0) < 256 ? 1 : 2
      if (w > limit) break
      i += ch.length
      if (/\s/.test(ch)) space = i
      if (/[，、。！？；：,;!?]/.test(ch)) punct = i
    }
    if (i < rest.length) {
      const chunk = rest.slice(0, i)
      const clause = [...chunk.matchAll(/\s+(?=(?:and|but|or|including|which|that|with|for)\s)/gi)]
        .filter((m) => m.index > i * 0.35 && rest.length - m.index < limit)
        .sort((a, b) => Math.abs(a.index - rest.length / 2) - Math.abs(b.index - rest.length / 2))[0]
      if (punct >= i * 0.35 && rest.length - punct >= 22) i = punct
      else i = clause?.index || space || i
    }
    parts.push(rest.slice(0, i).trim())
    rest = rest.slice(i).trim()
  }
  return parts
}

export function draft(name, source) {
  const shots = []
  const lines = source
    .replace(/\r\n?/g, '\n')
    .trim()
    .split(/\n+/)
    .map((s) => s.trim())
    .filter(Boolean)
  const segmenter =
    typeof Intl.Segmenter === 'function' ? new Intl.Segmenter('zh', { granularity: 'sentence' }) : null
  let limited = false,
    heading = ''
  function add(label, text, quote) {
    // Remove leading connective words from the display heading only.
    // The full sentence remains available as evidence in every split shot.
    const clean = text
      .replace(/\s+(?:see |at )?\([^()]*\b(?:19|20)\d\d[a-z]?\)/g, '')
      .replace(/^(?:(?:but|and|also|including|for|with|or|that|which)\s+)+/i, '')
      .replace(/[.。]$/, '')
    const phrase = clean.split(/[，：。！？,;:!?]/)[0] || text
    const lead = splitLong(phrase, 46)[0]
    const title =
      label ||
      heading ||
      (shots.length === 0 && name.trim()) ||
      (lead.length < phrase.length ? lead + '…' : lead)
    const shot = makeShot(shots.length, String(title).slice(0, 140), text, quote.slice(0, 2400))
    if (shots.length >= maxShots || duration(shots) + shot.seconds > maxTime) {
      limited = true
      return
    }
    shots.push(shot)
    heading = ''
  }
  for (const line of lines) {
    if (limited) break
    if (/^#{1,6}\s+/.test(line)) {
      heading = line.replace(/^#+\s+/, '')
      continue
    }
    const specified = line.match(/^([^|｜]{1,140})\s*[|｜]\s*(.+)$/)
    if (specified && specified[2].length <= 330) {
      add(specified[1].trim(), specified[2].trim(), specified[2].trim())
      continue
    }
    const sentences = segmenter
      ? [...segmenter.segment(line)].map((x) => x.segment.trim())
      : line.split(/(?<=[。？！!?])|(?<=\.)\s+/)
    for (const sentence of sentences) {
      if (limited) break
      for (const block of splitLong(sentence, 146)) {
        if (limited) break
        if (!block) continue
        add('', block, sentence)
      }
    }
  }
  if (!shots.length) throw Error('请至少填写一个完整句子。')
  return { shots, limited }
}

export function timeline(shots) {
  let start = 0
  return shots.map((shot, i) => {
    const end = round(start + shot.seconds)
    const lines = splitLong(shot.caption.replace(/\s+/g, ' '), 80)
    const length = lines.reduce((n, s) => n + s.length, 0)
    let n = 0
    const cues = lines.map((text) => {
      const a = start + (shot.seconds * n) / length
      n += text.length
      return { start: a, end: start + (shot.seconds * n) / length, text }
    })
    const item = { ...shot, i, start, end, cues }
    start = end
    return item
  })
}
export const current = (track, t) => track.find((s) => s.end > t) || track.at(-1)
export function srt(track) {
  return track
    .flatMap((s) => s.cues)
    .map(
      ({ start, end, text }, i) =>
        i + 1 + '\r\n' + time(start, true) + ' --> ' + time(end, true) + '\r\n' + text + '\r\n',
    )
    .join('\r\n')
}

function numbers(text) {
  return text.normalize('NFKC').match(/[+-]?\d+(?:[.,]\d+)*(?:%|‰)?/g) || []
}
export function unverified(s) {
  const source = new Set(numbers(s.evidence))
  return [...new Set(numbers(s.title + ' ' + s.caption).filter((x) => !source.has(x)))]
}
export function check(shots) {
  if (!Array.isArray(shots) || shots.length < 1 || shots.length > maxShots)
    throw Error('请保留 1 到 24 个镜头。')
  for (const [i, s] of shots.entries()) {
    if (!s || typeof s.title !== 'string' || !s.title.trim() || s.title.length > 140)
      throw Error('请检查镜头 ' + (i + 1) + ' 的标题。')
    if (
      typeof s.caption !== 'string' ||
      s.caption.length > 330 ||
      typeof s.evidence !== 'string' ||
      s.evidence.length > 2400 ||
      !Number.isFinite(s.seconds) ||
      s.seconds < 1 ||
      s.seconds > 30 ||
      round(s.seconds) !== s.seconds ||
      !motifs.includes(s.motif) ||
      !transitions.includes(s.transition) ||
      !['dark', 'light'].includes(s.mode)
    )
      throw Error('请检查镜头 ' + (i + 1) + ' 的内容和时长。')
  }
  if (duration(shots) > maxTime) throw Error('总时长最多 180 秒，请缩短镜头。')
}
