import { renderer } from './render.js'

// Compatibility path for browsers without a worker video encoder. Capture
// at playback speed, with audio routed only into the recording stream.
export async function record(track, width, height, fps, voice, signal, progress) {
  if (!window.MediaRecorder || !HTMLCanvasElement.prototype.captureStream)
    throw Error('当前浏览器缺少视频编码器，建议使用桌面版 Chrome 或 Edge。')
  const mime = ['video/mp4', 'video/webm;codecs=vp9' + (voice ? ',opus' : ''), 'video/webm'].find((s) =>
    MediaRecorder.isTypeSupported(s),
  )
  if (!mime) throw Error('浏览器不支持录制 MP4 或 WebM。')
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const draw = renderer(canvas)
  const stream = canvas.captureStream(fps)
  const total = track.at(-1).end
  const chunks = []
  let ctx
  try {
    let source
    if (voice) {
      ctx = new AudioContext()
      if (ctx.state === 'suspended') await ctx.resume()
      const dest = ctx.createMediaStreamDestination()
      source = ctx.createBufferSource()
      source.buffer = voice
      source.connect(dest)
      stream.addTrack(dest.stream.getAudioTracks()[0])
    }
    signal.throwIfAborted()
    const recorder = new MediaRecorder(stream, {
      mimeType: mime,
      videoBitsPerSecond: height === 720 ? 4800000 : 8800000,
    })
    let raf
    const stop = () => {
      cancelAnimationFrame(raf)
      if (recorder.state !== 'inactive') recorder.stop()
    }
    const done = new Promise((resolve, reject) => {
      recorder.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data)
      }
      recorder.onstop = resolve
      recorder.onerror = (e) => reject(e.error)
    })
    draw(track, 0)
    recorder.start(1000)
    const start = performance.now()
    source?.start()
    signal.addEventListener('abort', stop, { once: true })
    function tick() {
      const t = (performance.now() - start) / 1000
      if (t >= total) {
        stop()
        return
      }
      draw(track, t)
      progress(t / total)
      raf = requestAnimationFrame(tick)
    }
    tick()
    try {
      await done
    } finally {
      stop()
    }
    signal.throwIfAborted()
    const buffer = new Blob(chunks, { type: mime })
    if (!buffer.size) throw Error('没有录到有效画面，请改用桌面浏览器。')
    return { buffer, ext: mime.includes('mp4') ? 'mp4' : 'webm' }
  } finally {
    stream.getTracks().forEach((t) => t.stop())
    await ctx?.close()
  }
}
