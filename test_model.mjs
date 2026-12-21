import {readFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
import {test} from 'node:test'
import {optimal, outcomes} from './model.mjs'

const html = readFileSync(new URL('./dist/play.html', import.meta.url), 'utf8')
const policy = JSON.parse(html.match(/id="policy">([^<]+)<\/script>/)[1])

test('a missed bid carries information, a missed two-sided quote does not', () => {
  const state = {left:2, p:0.5, q:0, cash:0}
  const [miss, fill] = outcomes(state, 'bid')
  assert.equal(miss.next.p, 5/7)
  assert.equal(fill.next.p, 1/5)
  assert.equal(optimal(policy, miss.next).action, 'bid')
  assert.equal(optimal(policy, fill.next).action, 'ask')
  assert.equal(outcomes(state, 'both')[0].next.p, 0.5)
})

function checkState(state) {
  const values = {}
  for (const action of ['bid', 'ask', 'both', 'pass']) {
    const branches = outcomes(state, action)
    if (!branches.length) continue
    let value = 0, mass = 0
    for (const {next, gain, probability} of branches) {
      assert.ok(Math.abs(next.q) <= 2)
      value += probability * (gain + optimal(policy, next).value)
      mass += probability
    }
    assert.ok(Math.abs(1 - mass) < 1e-12)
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
