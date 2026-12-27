export function optimal(policy, {left, q, p}) {
  if (!left) return {value:0}
  const rows = policy[left + ',' + q]
  let lo = 0, hi = rows.length
  while (lo + 1 < hi) {
    const mid = Math.floor((lo + hi) / 2)
    if (rows[mid][0] <= p) lo = mid
    else hi = mid
  }
  const [, low, high, action] = rows[lo]
  return {action, value:(1 - p) * low + p * high}
}

export function outcomes({left, q, p, cash}, action) {
  if (!['bid', 'ask', 'both', 'pass'].includes(action)) throw new RangeError('Unknown quote')
  if (left <= 0) return []
  const bid = Number(action === 'bid' || action === 'both')
  const ask = Number(action === 'ask' || action === 'both')
  if ((bid && q === 2) || (ask && q === -2)) return []
  // The unquoted side and idle orders both appear as a missed fill.
  const events = [['No fill', 0, 6 - 4 * bid - ask, 6 - bid - 4 * ask]]
  if (bid) events.push(['Bid filled', 1, 4, 1])
  if (ask) events.push(['Ask filled', -1, 1, 4])
  return events.map(([name, change, low, high]) => {
    const weight = (1 - p) * low + p * high
    const next = {left:left - 1, q:q + change, p:p * high / weight,
                  cash:cash + Math.abs(change), name, action}
    const gain = Math.abs(change) + change * (4 * next.p - 2)
    return {next, probability:weight / 6, gain}
  })
}
