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
