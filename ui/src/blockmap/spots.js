import plan from './neighbourhood.json'

// Which places of a world have a spot on the street blocks. Kept apart from the 3D engine so it costs nothing to ask.
const SPOTS = new Set(plan.spots.map((s) => s.place))

// Every building or area of the region has a spot, so the blocks can stand in for the pins.
export function onBlocks(places) {
  const region = places.find((p) => !p.parent)
  const sites = region ? places.filter((p) => p.parent === region.id) : []
  return sites.length > 0 && sites.every((p) => SPOTS.has(p.id))
}

// A room without a spot of its own shows at the building it is in.
export function spotFor(id, byId) {
  for (let p = byId[id], n = 0; p && n < 8; p = byId[p.parent], n += 1) if (SPOTS.has(p.id)) return p.id
  return null
}
