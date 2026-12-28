export const $ = (id) => document.getElementById(id)
const root = document.documentElement
const themes = { auto: '自动', light: '浅色', dark: '深色' }
function theme(value) {
  if (!Object.hasOwn(themes, value)) value = 'auto'
  if (value === 'auto') delete root.dataset.theme
  else root.dataset.theme = value
  $('theme').textContent = themes[value]
  $('theme').setAttribute('aria-label', '主题为' + themes[value] + '，切换主题')
}
try {
  theme(localStorage.getItem(root.dataset.key))
} catch {
  theme('auto')
}
$('theme').onclick = () => {
  const value = { auto: 'light', light: 'dark', dark: 'auto' }[root.dataset.theme || 'auto']
  theme(value)
  try {
    localStorage.setItem(root.dataset.key, value)
  } catch {}
}

let timer
export function notify(message) {
  clearTimeout(timer)
  $('notice').textContent = message
  $('notice').hidden = false
  timer = setTimeout(() => {
    $('notice').hidden = true
  }, 5200)
}

export function download(name, data, type = 'text/plain;charset=utf-8') {
  const url = URL.createObjectURL(data instanceof Blob ? data : new Blob([data], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = name.replace(/[\\/:*?"<>|\x00-\x1f]/g, '-')
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 30000)
}

export function fileInput(id, handler, area) {
  const input = $(id)
  async function receive(file) {
    if (!file) return
    try {
      await handler(file)
    } catch (error) {
      notify(error.message || '无法打开文件，请检查格式。')
    }
  }
  input.onchange = () => {
    receive(input.files[0])
    input.value = ''
  }
  if (!area) return
  const box = $(area)
  box.dataset.drop = ''
  box.ondragover = (e) => {
    e.preventDefault()
    box.classList.add('over')
  }
  box.ondragleave = () => box.classList.remove('over')
  box.ondrop = (e) => {
    e.preventDefault()
    box.classList.remove('over')
    receive(e.dataTransfer.files[0])
  }
}
