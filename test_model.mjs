import {readFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
import {test} from 'node:test'
import {optimal, outcomes} from './model.mjs'

const html = readFileSync(new URL('./dist/play.html', import.meta.url), 'utf8')
const policy = JSON.parse(html.match(/id="policy">([^<]+)<\/script>/)[1])

test('the walkthrough embeds the tested model', () => {
  const source = readFileSync(new URL('./model.mjs', import.meta.url), 'utf8')
  assert.ok(html.includes(source), 'rebuild dist/play.html from model.mjs')
})

test('a missed bid carries information, a missed two-sided quote does not', () => {
  const state = {left:2, p:0.5, q:0, cash:0}
  const [miss, fill] = outcomes(state, 'bid')
  assert.equal(miss.next.p, 5/7)
  assert.equal(fill.next.p, 1/5)
  assert.equal(optimal(policy, miss.next).action, 'bid')
  assert.equal(optimal(policy, fill.next).action, 'ask')
  assert.equal(outcomes(state, 'both')[0].next.p, 0.5)
})

test('settlement ends the game and misspelled quotes cannot become a pass', () => {
  const state = {left:0, q:0, p:0.5, cash:0}
  for (const action of ['bid', 'ask', 'both', 'pass']) {
    assert.deepEqual(outcomes(state, action), [])
  }
  assert.throws(() => outcomes({...state, left:1}, 'bdi'), RangeError)
})

function checkState(state) {
  const values = {}
  for (const action of ['bid', 'ask', 'both', 'pass']) {
    const branches = outcomes(state, action)
    if (!branches.length) continue
    let value = 0, mass = 0, posteriorMean = 0
    for (const {next, gain, probability} of branches) {
      assert.ok(Math.abs(next.q) <= 2)
      assert.equal(next.left, state.left - 1)
      const change = next.q - state.q
      assert.equal(next.cash, state.cash + Math.abs(change))
      assert.ok(probability > 0 && next.p >= 0 && next.p <= 1)
      const markedGain = next.cash - state.cash + change * (4 * next.p - 2)
      assert.ok(Math.abs(markedGain - gain) < 1e-12)
      posteriorMean += probability * next.p
      value += probability * (gain + optimal(policy, next).value)
      mass += probability
    }
    assert.ok(Math.abs(1 - mass) < 1e-12)
    assert.ok(Math.abs(posteriorMean - state.p) < 1e-12)
    values[action] = value
  }
  const {action, value} = optimal(policy, state)
  assert.ok(Math.abs(Math.max(...Object.values(values)) - value) < 1e-11)
  assert.ok(Math.abs(values[action] - value) < 1e-11)
}

test('the bundled policy satisfies the Bellman equation on a dense grid', () => {
  for (let left = 1; left <= 12; left++) {
    for (let q = -2; q <= 2; q++) {
      for (let i = 0; i <= 1000; i++) {
        const state = {left, q, p:i/1000, cash:0}
        checkState(state)
      }
    }
  }
})

test('every policy interval works at its switch and midpoint', () => {
  // Some intervals are narrower than the 0.001 spacing of the uniform grid.
  for (const [key, rows] of Object.entries(policy)) {
    const [left, q] = key.split(',').map(Number)
    assert.equal(rows[0][0], 0, key)
    for (const [i, [start, , , action]] of rows.entries()) {
      const end = rows[i + 1]?.[0] ?? 1
      assert.ok(start < end && end <= 1, key + ' interval ' + i)
      for (const p of [start, (start + end) / 2]) {
        const state = {left, q, p, cash:3}
        assert.equal(optimal(policy, state).action, action)
        checkState(state)
      }
    }
  }
})
