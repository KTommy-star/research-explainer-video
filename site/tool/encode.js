import {
  Output,
  BufferTarget,
  Mp4OutputFormat,
  WebMOutputFormat,
  CanvasSource,
  AudioSampleSource,
  AudioSample,
  canEncodeVideo,
  canEncodeAudio,
} from './vendor/media.js'
import { renderer } from './render.js'
import { timeline } from './story.js'

async function choose(size, audio) {
  for (const [video, sound, ext] of [
    ['avc', 'aac', 'mp4'],
    ['vp9', 'opus', 'webm'],
    ['vp8', 'opus', 'webm'],
  ]) {
    if ((await canEncodeVideo(video, size)) && (!audio || (await canEncodeAudio(sound, audio))))
      return { video, sound, ext }
  }
}

async function addAudio(audio, channels, config, length) {
  // Feed half-second blocks so the encoder never has to buffer all of a
  // three-minute soundtrack. A short narration is padded with silence.
  const n = config.numberOfChannels
  for (let i = 0; i < length; i += 24000) {
    const count = Math.min(length - i, 24000)
    const data = new Float32Array(n * count)
    for (let c = 0; c < n; c++) data.set(channels[c].subarray(i, i + count), c * count)
    const sample = new AudioSample({
      data,
      numberOfChannels: n,
      format: 'f32-planar',
      sampleRate: 48000,
      timestamp: i / 48000,
    })
    try {
      await audio.add(sample)
    } finally {
      sample.close()
    }
  }
  audio.close()
}

async function encode({ shots, width, height, fps, channels }) {
  const bitrate = height === 720 ? 4400000 : fps === 60 ? 10500000 : 7200000
  const size = { width, height, bitrate, frameRate: fps }
  const config = channels?.length
    ? { sampleRate: 48000, numberOfChannels: channels.length, bitrate: 128000 }
    : null
  const choice = await choose(size, config)
  if (!choice || typeof OffscreenCanvas === 'undefined') {
    postMessage({ fallback: true })
    return
  }
  const { ext } = choice
  const target = new BufferTarget()
  const format = ext === 'mp4' ? new Mp4OutputFormat({ fastStart: 'in-memory' }) : new WebMOutputFormat()
  const output = new Output({ target, format })
  const canvas = new OffscreenCanvas(width, height)
  const video = new CanvasSource(canvas, { codec: choice.video, bitrate, keyFrameInterval: 2 })
  output.addVideoTrack(video, { frameRate: fps })
  const audio = config ? new AudioSampleSource({ codec: choice.sound, bitrate: config.bitrate }) : null
  if (audio) output.addAudioTrack(audio)
  const draw = renderer(canvas)
  const track = timeline(shots)
  const seconds = track.at(-1).end
  const frames = Math.round(seconds * fps)
  await output.start()
  async function addVideo() {
    for (let i = 0; i < frames; i++) {
      draw(track, i / fps)
      await video.add(i / fps, 1 / fps)
      if (i % 10 === 0) postMessage({ progress: i / frames, ext })
    }
    video.close()
  }
  await Promise.all([addVideo(), audio && addAudio(audio, channels, config, Math.round(seconds * 48000))])
  await output.finalize()
  if (!target.buffer?.byteLength) throw Error('编码器没有返回有效视频。')
  postMessage({ buffer: target.buffer, ext, frames }, [target.buffer])
}

self.onmessage = ({ data }) =>
  encode(data).catch((error) => postMessage({ error: error.message || '视频编码失败。' }))
