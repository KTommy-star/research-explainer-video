export function joinLines(lines) {
  return lines
    .join('\n')
    .replace(/\u00ad\n?/g, '')
    .replace(/(\p{Ll})-\n(?=\p{Ll})/gu, '$1')
    .replace(/\s+/g, ' ')
    .replace(/(\p{Script=Han}) (?=\p{Script=Han})/gu, '$1')
    .trim()
}

const heading = /^(abstract|summary|摘\s*要|概\s*要)(?:\s*[:：.‐—–-]\s*|\s+|$)/i
const boundary =
  /^(?:(?:[I1]+[.、]?\s*)?(?:introduction\b|background$|references$|statement of need$|引言|绪论|参考文献)|key\s*words?\b|index terms?\b|关键词|关键字|figure\s+\d|图\s*\d)/i

// Stop at a section break or smaller running footer. Do not silently
// include the entire paper if a document has no usable abstract.
export function extractSummary(rows) {
  for (let i = 0; i < rows.length; i++) {
    const marker = rows[i].text.match(heading)
    if (!marker) continue
    const inline = rows[i].text.slice(marker[0].length).trim()
    if (/^summary$/i.test(marker[1]) && inline && !/[:：—–-]/.test(marker[0])) continue
    const lines = inline ? [inline] : []
    let size = 0
    for (const row of rows.slice(i + 1, i + 121)) {
      if (boundary.test(row.text) || /^[-–—\d\s]+$/.test(row.text)) break
      if (size && (row.size < size * 0.85 || (row.size > size * 1.15 && row.text.length < 90))) break
      size ||= row.size
      lines.push(row.text)
    }
    const abstract = joinLines(lines)
    if (abstract.length >= 15 && abstract.length <= 5000)
      return {
        abstract,
        section: marker[1],
        checkEnd: !/[。.!?！？)）”"]$/u.test(abstract),
      }
  }
  return null
}
