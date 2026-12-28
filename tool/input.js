function section(text) {
  return text
    .replace(/\r/g, '')
    .replace(/^\s*(?:References|Bibliography|参考文献)\s*$[\s\S]*/im, '')
    .replace(/\n(?!\n|\s*[#\d]+[. ]|[A-Z][A-Z ]+\n)/g, ' ')
    .replace(/([\u3400-\u9fff]) +(?=[\u3400-\u9fff])/gu, '$1')
    .trim()
}
export async function contents(file) {
  if (/\.pdf$/i.test(file.name)) {
    const { readPaper } = await import('./paper.js')
    const { title, abstract, text, page, checkEnd, section: label } = await readPaper(file)
    return {
      title,
      text: abstract || section(text),
      note: abstract
        ? '第 ' + page + ' 页 · ' + label + (checkEnd ? '，摘要结尾可能不完整，请对照下页补齐。' : '')
        : '未定位摘要，已取前 12 页以内的文字，请先删去页眉和作者信息',
      pdf: file,
    }
  }
  if (!/\.(tex|txt|md)$/i.test(file.name) || file.size > 2 * 1024 ** 2)
    throw Error('请使用 PDF、2 MB 内的 TeX / TXT / Markdown 或本工具保存的 ZIP。')
  const raw = await file.text()
  if (/\.tex$/i.test(file.name)) {
    const { latex } = await import('./latex.js')
    const { title, abstract, text } = latex(raw)
    return { title, text: abstract || text, note: abstract ? 'LaTeX 摘要' : 'LaTeX 章节正文' }
  }
  const title = raw.match(/^#\s+([^\n]+)/)?.[1] || ''
  return { title, text: raw.replace(/^#\s+[^\n]+\n/, ''), note: '本地讲稿' }
}

export async function pageImage(pdf, number) {
  const { openPDF } = await import('./paper.js')
  const doc = await openPDF(pdf)
  try {
    if (!Number.isInteger(number) || number < 1 || number > doc.numPages)
      throw Error('可选页码为 1 到 ' + doc.numPages + '。')
    const page = await doc.getPage(number)
    const base = page.getViewport({ scale: 1 })
    const viewport = page.getViewport({ scale: 1800 / Math.max(base.width, base.height) })
    const canvas = document.createElement('canvas')
    canvas.width = Math.ceil(viewport.width)
    canvas.height = Math.ceil(viewport.height)
    await page.render({ canvas, viewport }).promise
    const blob = await new Promise((resolve) => canvas.toBlob(resolve))
    if (!blob) throw Error('页面渲染失败。')
    return new File([blob], 'page-' + number + '.png', { type: 'image/png' })
  } finally {
    await doc.loadingTask.destroy()
  }
}

export async function illustration(file) {
  if (!/^image\/(png|jpeg|webp)$/.test(file.type) || file.size > 14 * 1024 ** 2)
    throw Error('请使用 14 MB 以内的 PNG、JPG 或 WebP。')
  let bitmap
  try {
    bitmap = await createImageBitmap(file)
  } catch {
    throw Error('图片无法读取。')
  }
  const { width, height } = bitmap
  if (width * height > 32e6) {
    bitmap.close()
    throw Error('图片最多 3200 万像素。')
  }
  // The original goes into the ZIP. Limit the in-memory preview to the
  // largest useful size for a single illustration on a 1080p frame.
  const s = Math.min(1, 1536 / width, 1212 / height)
  if (s < 1) {
    const copy = await createImageBitmap(bitmap, {
      resizeWidth: Math.max(1, Math.round(s * width)),
      resizeHeight: Math.max(1, Math.round(s * height)),
      resizeQuality: 'high',
    })
    bitmap.close()
    bitmap = copy
  }
  return { file, bitmap }
}

export async function narration(file) {
  if (!/^audio\/(wav|x-wav|mp4|x-m4a|mpeg|ogg|webm)$/.test(file.type) || file.size > 38 * 1024 ** 2)
    throw Error('请使用 38 MB 内的 WAV、MP3、M4A、Ogg 或 WebM 音频。')
  const ctx = new OfflineAudioContext(2, 1, 48000)
  let buffer
  try {
    buffer = await ctx.decodeAudioData(await file.arrayBuffer())
  } catch {
    throw Error('此浏览器无法解码该音频，请转换为 WAV 或 MP3。')
  }
  if (buffer.duration > 300 || buffer.numberOfChannels > 2)
    throw Error('请使用 5 分钟内的单声道或双声道旁白。')
  return { buffer, file }
}
