function group(src, start) {
  let level = 0
  for (let i = start; i < src.length; i++) {
    if (src[i] === '\\') {
      i++
      continue
    }
    if (src[i] === '{') level++
    if (src[i] === '}' && --level === 0) return src.slice(start + 1, i)
  }
  return ''
}
export function clean(s) {
  return s
    .replace(
      /\\(?:cite\w*|ref|label|thanks|footnote|includegraphics|url|email|affiliation)\*?(?:\[[^\]]*\])?\{[^{}]*\}/g,
      '',
    )
    .replace(/\\(?:begin|end)\{[^{}]*\}/g, ' ')
    .replace(/\\(?:textbf|emph|mathrm|textit|text|textrm|textsc|mbox|LaTeX|protect)\b/g, '')
    .replace(/\\and\b/g, ', ')
    .replace(/\\\\/g, ' ')
    .replace(/\\([%&#$_])/g, '$1')
    .replace(/[{}]/g, '')
    .replace(/[~\s]+/g, ' ')
    .trim()
}

export function latex(input) {
  const raw = input.replace(/(?<!\\)%[^\n]*/g, '')
  function command(name) {
    const m = new RegExp('\\\\' + name + '\\s*(?:\\[[^\\]]*\\]\\s*)?\\{').exec(raw)
    return m ? clean(group(raw, m.index + m[0].length - 1)) : ''
  }
  const title = command('title')
  const abstract = clean(
    raw.match(/\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}/)?.[1] || command('abstract'),
  )
  const body = raw
    .split(/\\begin\{document\}/)
    .pop()
    .split(/\\(?:bibliography|end\{document\}|begin\{thebibliography\})/)[0]
  const chunks = body
    .split(/\\(?:sub)*section\*?\{/)
    .slice(1, 25)
    .map((s) => {
      const heading = group('{' + s, 0)
      const text = clean(s.slice(heading.length + 1).split(/\\begin\{(?:figure|table|equation)/)[0])
      return { title: clean(heading), text }
    })
    .filter((c) => c.title && c.text)
  if (!title && !abstract && !chunks.length) throw Error('未找到论文标题、摘要或章节，请检查 LaTeX 主文件。')
  return { title, abstract, authors: command('author'), chunks, text: chunks.map((c) => c.text).join('\n') }
}
