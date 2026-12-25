// What a place is for, read from its name, so a place nobody has modelled still gets the right
// furniture. Plain words in, one word out (no three.js), so it is tested in node.

const RULES = [
  ['bbq', /barbecue|\bbbq\b|barbie|grill area/], ['pool', /\bpool\b|\bspa pool|swimming/], ['spa', /massage|\bspa\b|treatment/],
  ['bathroom', /bath|ensuite|en-suite|washroom|toilet|shower|powder room/], ['kitchen', /kitchen|galley|pantry/], ['laundry', /laundry|utility room/],
  ['garage', /garage|workshop|\bshed\b|carport/], ['cafe', /caf[eé]|coffee|\bbar\b|\bpub\b|tavern|\binn\b|restaurant|diner|food court|canteen|bakery/],
  ['library', /library|study|office|classroom|lecture|bookshop|reading room|archive/], ['shop', /shop|\bmall\b|store|market|boutique/],
  ['bedroom', /bed ?room|guest room|\bdorm|nursery|keeper'?s room/], ['lounge', /lounge|living room|sitting room|family room|\bden\b/],
  ['patio', /patio|deck|terrace|balcony|veranda|rooftop/], ['garden', /garden|yard|\bpark\b|lawn|meadow|forest|woods/], ['hall', /hall|corridor|lobby|foyer|landing|stairs|entrance/],
]
const OUTSIDE = new Set(['bbq', 'pool', 'patio', 'garden', 'street'])

export function roomKind({ id = '', name = '', kind = '' } = {}) {
  const words = `${name} ${id.replace(/-/g, ' ')}`.toLowerCase()
  const open = kind === 'outdoor' || kind === 'area' || kind === 'region'
  for (const [k, re] of RULES) if (re.test(words) && (OUTSIDE.has(k) || !open)) return k
  return open ? 'street' : kind === 'building' ? 'hall' : 'lounge'
}
export const isOutside = (k) => OUTSIDE.has(k)

/** How light it is outside, 0 (night) to 1 (day), and how golden (dawn, dusk), from an ISO time. */
export const daylight = (iso = '') => daylightAt(hourOf(iso))
export function hourOf(iso = '') { const m = /T(\d\d):(\d\d)/.exec(iso); return m ? +m[1] + m[2] / 60 : 22 }
export function daylightAt(h) {
  const ramp = (a, b) => { const u = Math.max(0, Math.min(1, (h - a) / (b - a))); return u * u * (3 - 2 * u) }
  const day = ramp(5.3, 7.8) * (1 - ramp(18, 20.3))
  return { day, gold: Math.max(0, 1 - Math.abs(day - 0.45) / 0.45) }
}
