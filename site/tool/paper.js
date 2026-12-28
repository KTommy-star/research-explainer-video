import { getDocument, GlobalWorkerOptions } from './vendor/pdf.min.mjs'

const vendor = new URL('./vendor/', import.meta.url).href
GlobalWorkerOptions.workerSrc = vendor + 'pdf.worker.min.mjs'

export async function openPDF(file) {
  if (file.size > 80 * 1024 ** 2) throw Error('PDF 超过 80 MB，请先提取需要的页面。')
  const task = getDocument({
    data: new Uint8Array(await file.arrayBuffer()),
    cMapUrl: vendor + 'cmaps/',
    cMapPacked: true,
    standardFontDataUrl: vendor + 'standard_fonts/',
    wasmUrl: vendor + 'wasm/',
    isEvalSupported: false,
    enableXfa: false,
    maxImageSize: 32000000,
  })
  try {
    return await task.promise
  } catch (error) {
    await task.destroy()
    throw Error(
      error.name === 'PasswordException'
        ? '文档已加密，请选择可读取的 PDF。'
        : '无法读取此 PDF，请检查文件。',
    )
  }
}

// Keep source sentences intact. The editor always exposes extracted copy for review.
export async function readPaper(file) {
  const pdf = await openPDF(file)
  try {
    const pages = []
    let title = ''
    for (let n = 1; n <= Math.min(pdf.numPages, 12); n++) {
      const page = await pdf.getPage(n)
      const content = await page.getTextContent()
      let line = '',
        max = 0,
        rows = []
      for (const item of content.items) {
        if (item.str == null) continue
        line += item.str
        max = Math.max(max, item.height || 0)
        if (item.hasEOL) {
          if (line.trim()) rows.push({ text: line.trim(), size: max })
          line = ''
          max = 0
        }
      }
      if (line.trim()) rows.push({ text: line.trim(), size: max })
      if (n === 1) {
        const candidates = rows.slice(0, 22).filter((r) => r.text.length >= 4)
        const big = Math.max(...candidates.map((r) => r.size))
        title = candidates
          .filter((r) => r.size >= 0.96 * big)
          .slice(0, 3)
          .map((r) => r.text)
          .join(' ')
          .slice(0, 300)
      }
      pages.push(rows.map((r) => r.text).join('\n'))
      page.cleanup()
    }
    const text = pages.join('\n\n').replace(/(\p{Ll})-\n(?=\p{Ll})/gu, '$1')
    if (text.trim().length < 15) throw Error('PDF 没有足够的文字层，请粘贴摘要或改用 LaTeX。')
    const abstract =
      pages[0].match(
        /(?:\babstract\b|摘\s*要)[\s:：.—–-]*([\s\S]{20,5000}?)(?=\n\s*(?:[I1][. ]+)?(?:introduct|key ?words?|index terms?|引言|关键词|绪论)|$)/i,
      )?.[1] || ''
    return { title, abstract: abstract.replace(/\s+/g, ' ').trim(), text }
  } finally {
    await pdf.loadingTask.destroy()
  }
}
