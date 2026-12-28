import { current, clamp, pad } from './story.js'

const tau = 2 * Math.PI
const ease = (n) => 1 - (1 - clamp(n, 0, 1)) ** 3
const palette = {
  dark: {
    base: '#0e1623',
    glow: '#1a3149',
    ink: '#f6f4e9',
    muted: '#a7b9ce',
    blue: '#80cbff',
    amber: '#ffb677',
    paper: '#192c42',
  },
  light: {
    base: '#f5f2ea',
    glow: '#e1e9f2',
    ink: '#151e2e',
    muted: '#526278',
    blue: '#1a608e',
    amber: '#b85420',
    paper: '#fdfcf6',
  },
}

function line(g, x, y, u, v, color, width = 2) {
  g.beginPath()
  g.moveTo(x, y)
  g.lineTo(u, v)
  g.lineWidth = width
  g.strokeStyle = color
  g.stroke()
}
function circle(g, x, y, r, color, stroke = 0) {
  g.beginPath()
  g.arc(x, y, r, 0, tau)
  if (stroke) {
    g.strokeStyle = color
    g.lineWidth = stroke
    g.stroke()
  } else {
    g.fillStyle = color
    g.fill()
  }
}
function shape(g, x, y, w, h, r, fill, stroke) {
  g.beginPath()
  g.roundRect(x, y, w, h, r)
  if (fill) {
    g.fillStyle = fill
    g.fill()
  }
  if (stroke) {
    g.strokeStyle = stroke
    g.lineWidth = 2
    g.stroke()
  }
}

// Draw geometry at each timestamp. Preview, poster and encoded frames share
// this renderer, including motion and the exact caption boundaries.
function lens(g, p, t) {
  g.rotate(0.035 * t)
  for (let i = 0; i < 120; i++) {
    const a = (i / 120) * tau,
      r = i % 10 === 0 ? 320 : i % 5 === 0 ? 330 : 340
    line(
      g,
      r * Math.cos(a),
      r * Math.sin(a),
      350 * Math.cos(a),
      350 * Math.sin(a),
      p.muted + (i % 10 ? '72' : 'ff'),
      i % 10 ? 1.5 : 3,
    )
  }
  const aperture = 0.63 + 0.1 * Math.sin(2.1 * t)
  circle(g, 0, 0, 303, p.blue + '77', 2)
  circle(g, 0, 0, 286, p.blue + '1a')
  g.save()
  g.rotate(-t * 0.18)
  for (let i = 0; i < 9; i++) {
    g.rotate(tau / 9)
    g.fillStyle = i % 3 === 1 ? p.blue + '42' : p.blue + '1d'
    g.beginPath()
    g.arc(0, 0, 274, 0, tau / 9)
    g.lineTo(125 * aperture, 98 * aperture)
    g.lineTo(30 * aperture, -154 * aperture)
    g.closePath()
    g.fill()
    line(g, 274, 0, 30 * aperture, -154 * aperture, p.blue, 2.5)
  }
  g.restore()
  const r = aperture * 150
  circle(g, 0, 0, r, p.base)
  circle(g, 0, 0, r, p.ink, 3)
  const c = g.createRadialGradient(-12, -24, 0, 0, 0, r)
  c.addColorStop(0, p.blue + 'cf')
  c.addColorStop(0.46, p.blue + '45')
  c.addColorStop(0.94, p.base)
  circle(g, 0, 0, r - 4, c)
  circle(g, -17, -29, 9, p.ink)
  const a = t * 0.85 - 0.4
  circle(g, 304 * Math.cos(a), 304 * Math.sin(a), 10, p.amber)
}
function stack(g, p, t) {
  const lift = Math.sin(1.4 * t) * 20
  for (let i = 4; i >= 0; i--) {
    const y = (i - 2) * (80 + lift * 0.34)
    g.save()
    g.translate(0, y)
    const angle = 0.54 + 0.07 * Math.sin(0.85 * t)
    g.transform(Math.cos(angle), Math.sin(angle) * 0.56, -Math.sin(angle), Math.cos(angle) * 0.56, 0, 0)
    shape(g, -225, -225, 450, 450, 32, i === 0 ? p.blue : p.paper + 'f5', i === 0 ? p.ink : p.blue)
    if (!i) {
      for (let j = 0; j < 6; j++) shape(g, -154, -133 + j * 52, 295 - (j % 3) * 37, 10, 5, p.base)
      circle(g, 142, 132, 21, p.amber)
    }
    g.restore()
  }
}
function grid(g, p, t) {
  for (let i = -4; i <= 4; i++)
    for (let j = -4; j <= 4; j++) {
      const phase = Math.sin(Math.hypot(i - 0.9, j + 0.5) * 1.15 - t * 2)
      const r = 27 + 5 * phase
      const color = i === 1 && j === -1 ? p.amber : p.blue
      g.globalAlpha = 0.62 + 0.34 * phase
      shape(g, i * 72 - r, j * 72 - r, r * 2, r * 2, 10, color)
    }
  g.globalAlpha = 1
  const y = 300 * Math.sin(t)
  line(g, -357, y, 357, y, p.ink, 2.5)
  circle(g, 357, y, 6, p.amber)
}
function flow(g, p, t, branch) {
  const n = branch ? 4 : 13
  for (let i = 0; i < n; i++) {
    const k = (i / (n - 1) - 0.5) * 2
    const color = i === Math.floor(n / 2) ? p.amber : p.blue
    const point = (u) => [
      -320 + 640 * u,
      branch
        ? k * (234 + 12 * Math.sin(t)) * (0.5 - 0.5 * Math.cos(Math.PI * u))
        : k * (215 + 18 * Math.sin(t + i * 0.21)) * Math.cos(u * Math.PI) + Math.sin(0.7 * t + u * 6.28) * 56,
    ]
    g.beginPath()
    for (let j = 0; j <= 72; j++) g.lineTo(...point(j / 72))
    g.strokeStyle = color + (branch ? 'd0' : '84')
    g.lineWidth = branch ? 5 : 2.6
    g.stroke()
    const pos = (t * 0.24 + i * 0.19) % 1
    circle(g, ...point(pos), branch ? 12 : 8, color)
    if (branch) {
      circle(g, ...point(1), 35, p.paper)
      circle(g, ...point(1), 35, color, 4)
      circle(g, ...point(1), 11, color)
    }
  }
  if (branch) {
    circle(g, -320, 0, 46, p.blue)
    circle(g, -320, 0, 15, p.base)
  }
}
const drawMotif = { lens, stack, grid, flow, branch: (g, p, t) => flow(g, p, t, true) }

const sans = 'Arial, "PingFang SC", "Microsoft YaHei", sans-serif'
const serif = 'Georgia, "Songti SC", "STSong", serif'
function wrap(g, words, width) {
  const lines = []
  let row = ''
  for (const token of words) {
    if (!row && /^\s+$/.test(token)) continue
    if (g.measureText(row + token).width <= width) {
      row += token
      continue
    }
    if (row) lines.push(row.trimEnd())
    row = token.trimStart()
    if (g.measureText(row).width > width) {
      row = ''
      for (const ch of token) {
        if (g.measureText(row + ch).width > width) {
          lines.push(row)
          row = ''
        }
        row += ch
      }
    }
  }
  if (row.trim()) lines.push(row.trim())
  return lines
}
function frameText(g, text, width, height, max, family, weight) {
  const words =
    text.match(/[A-Za-z0-9À-ž]+(?:['’-][A-Za-z0-9À-ž]+)*[.,;?!:]?|\s+|.[，。、：；！？）」》]*/gu) || []
  let lo = 12,
    hi = max,
    layout
  while (lo <= hi) {
    const size = Math.floor((lo + hi) / 2)
    g.font = weight + ' ' + size + 'px ' + family
    const lines = wrap(g, words, width)
    const step = Math.round(size * 1.31)
    if (lines.length * step <= height) {
      layout = { lines, step, font: g.font }
      lo = size + 1
    } else hi = size - 1
  }
  // Balance short final lines, especially Chinese titles and punctuation.
  if (layout?.lines.length > 1) {
    g.font = layout.font
    let a = Math.floor(width * 0.38),
      b = width
    for (let i = 0; i < 8; i++) {
      const m = (a + b) / 2,
        lines = wrap(g, words, m)
      if (lines.length <= layout.lines.length) {
        layout.lines = lines
        b = m
      } else a = m
    }
  }
  return layout || { lines: [text], font: '24px ' + family, step: 32 }
}
function place(g, layout, x, y, color, align = 'left') {
  const { lines, step, font } = layout
  g.font = font
  g.textBaseline = 'middle'
  g.textAlign = align
  g.fillStyle = color
  for (const [i, row] of lines.entries()) g.fillText(row, x, y + (i - (lines.length - 1) / 2) * step)
}

// Reuse measured typography across frames. Names and text stay in the editor
// and the encoding worker; they are never interpolated into markup.
export function renderer(canvas) {
  const g = canvas.getContext('2d', { alpha: false })
  const cache = new Map()
  function layout(text, caption = false) {
    const key = (caption ? 'c' : 't') + text
    if (!cache.has(key)) {
      if (cache.size > 90) cache.clear()
      cache.set(
        key,
        caption
          ? frameText(g, text, 1630, 140, 47, sans, 500)
          : frameText(g, text, 862, 522, 114, serif, 700),
      )
    }
    return cache.get(key)
  }
  return (track, t) => {
    const shot = current(track, t)
    const p = palette[shot.mode]
    const dt = t - shot.start
    const reveal = ease(dt / 0.74)
    const incoming = shot.i && shot.transition !== 'cut' ? 1 - ease(dt / 0.63) : 0
    const end = track.at(-1).end
    g.setTransform(canvas.width / 1920, 0, 0, canvas.height / 1080, 0, 0)
    const glow = g.createRadialGradient(1450, 436, 0, 1450, 436, 930)
    glow.addColorStop(0, p.glow)
    glow.addColorStop(1, p.base)
    g.fillStyle = glow
    g.fillRect(0, 0, 1920, 1080)
    g.save()
    if (shot.transition === 'whip') g.translate(incoming * 730, 0)
    const color = shot.i % 3 === 1 ? p.amber : p.blue
    const label = pad(shot.i + 1) + '   /   ' + pad(track.length)
    g.font = '600 30px ui-monospace, Menlo, monospace'
    g.textBaseline = 'middle'
    g.textAlign = 'left'
    g.fillStyle = p.muted
    g.fillText(label, 125, 103)
    line(g, 389, 103, 1794, 103, p.muted + '65')
    circle(g, 1794, 103, 8, color)
    const header = layout(shot.title)
    const titleY = 474 + 24 * (1 - reveal)
    const top = titleY - header.step * header.lines.length * 0.5
    shape(g, 126, top - 47, 104 + 54 * reveal, 9, 4, color)
    place(g, header, 122, titleY, p.ink)
    g.save()
    g.translate(1438, 467 + 9 * Math.sin(dt * 0.9))
    if (shot.bitmap) {
      const pic = shot.bitmap
      const s = Math.min(768 / pic.width, 606 / pic.height)
      const w = pic.width * s,
        h = pic.height * s
      shape(g, -w / 2 - 16, -h / 2 - 16, w + 32, h + 32, 13, '#ffffff')
      g.imageSmoothingQuality = 'high'
      g.drawImage(pic, -w / 2, -h / 2, w, h)
    } else {
      const s = 0.87 + 0.045 * reveal + 0.013 * Math.sin(dt * 0.82)
      g.scale(s, s)
      drawMotif[shot.motif](g, p, dt)
    }
    g.restore()
    const cue = shot.cues.find((c) => c.end > t) || shot.cues.at(-1)
    if (cue) place(g, layout(cue.text, true), 960, 912, p.ink, 'center')
    line(g, 126, 1017, 1794, 1017, p.muted + '5c', 3)
    line(g, 126, 1017, 126 + (1668 * t) / end, 1017, color, 5)
    for (const a of track.slice(1)) {
      const x = 126 + (1668 * a.start) / end
      line(g, x, 1010, x, 1024, p.muted, 2)
    }
    g.restore()
    if (incoming > 0 && shot.transition === 'curtain') {
      g.fillStyle = p.blue
      g.fillRect(0, 0, 1920 * incoming, 1080)
      g.fillStyle = p.paper
      g.fillRect(0, 0, 1840 * incoming, 1080)
    }
  }
}
