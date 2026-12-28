import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { draft, timeline, check, current, srt, unverified } from '../tool/story.js'
test('keeps excerpts, checks new numbers, and shares exact cuts with SRT', () => {
  const { shots } = draft('', '测量 | 比较 2 张图。\n结果 | 只看原始数据。')
  assert.equal(shots.length, 2)
  shots[0].seconds = 1.3
  check(shots)
  const track = timeline(shots)
  assert.equal(current(track, 1.3).i, 1)
  assert.match(srt(track), /00:00:01,300 -->/)
  shots[0].caption = '共 4 张图。'
  assert.deepEqual(unverified(shots[0]), ['4'])
  shots[0].seconds = -1
  assert.throws(() => check(shots))
})
test('project links to a local tool without loading a vendor bundle on entry', () => {
  const html = (path) => readFileSync(new URL(path, import.meta.url), 'utf8')
  assert.match(html('../index.html'), /href="tool\/"/)
  const tool = html('../tool/index.html')
  assert.match(tool, /type="module" src="app.js"/)
  assert.doesNotMatch(tool, /<script[^>]+src="(?:https?:|vendor\/)/)
})

import { extractSummary } from '../tool/excerpt.js'
test('summary excludes sidebar, next heading and small print', () => {
  const row = (text, size = 10) => ({ text, size })
  const start = [row('By A'), row('Summary', 14), row('A measure-'), row('ment of light.')]
  for (const end of [row('Next topic', 14), row('footer', 8), row('Keywords: examples')])
    assert.equal(extractSummary([...start, end]).abstract, 'A measurement of light.')
  assert.equal(extractSummary([row('Summary of other work'), row('Another topic entirely.')]), null)
  assert.equal(
    extractSummary([row('摘 要：我们用三个样本测试'), row('不同字号的可读性。'), row('关键词：图')]).abstract,
    '我们用三个样本测试不同字号的可读性。',
  )
})

test('friendly headings preserve complete source evidence and explicit titles', () => {
  const source =
    'A long explanation of a design choice, including how we test the output and how we compare it with other examples, and how we report each individual result.'
  const { shots } = draft('', source)
  assert.ok(shots.length > 1)
  assert.ok(shots.every((s) => s.evidence === source && s.title.length <= 47))
  assert.equal(shots.map((s) => s.caption).join(' '), source)
  assert.equal(draft('', 'One | Text.').shots[0].title, 'One')
})
