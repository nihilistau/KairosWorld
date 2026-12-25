// What can be given another colour, in the words people use for it. A model names its materials for
// whoever built it ("cloth-back-left"); here they become "the sofa". The engine is told the words that
// fit where you are (wish.py knows their synonyms), and answers with one of them.
// No three.js here, so it is tested in node against the models that ship.

const WORDS = {
  walls: /^(wall|wall-paint|wall-pier|wall-far|wall-left|wall-near|reveal|nib|nib-face|well|bath-wall(-near-apart)?|garage-wall(-near-apart)?|return(-near)?|tile-wall|plaster|shop-wall)$/,
  floor: /^(floor|tile-floor|terrazzo|concrete)$/, ceiling: /^ceiling$/,
  sofa: /^(sofa|sofa-pipe|cloth-back-.*|back-cloth-.*)$/, cushions: /^(cloth-cushion-.*|cushion|cushion-\(.*|scatter-.*|pool-pillow)$/, throw: /^(cloth-throw|throw-fringe|throw)$/,
  rug: /^(rug|runner|runner-hem|laundry-rug|rug-hem|mat|mat-edge)$/, curtains: /^(curtain|curtain-far|cloth-curtain|sheer|blind)$/,
  bed: /^(duvet|duvet-fold|duvet-foot|piping|bed-base)$/, pillows: /^pillow(-.*)?$/, sheets: /^sheet$/, headboard: /^headboard(-piping.*)?$/,
  chair: /^(chair|chair-cloth|chair-plain|seat)$/, stools: /^(stool|stool-top|stool-pad|stool-seat|ring-stool-(side|seam)-.*)$/,
  cupboards: /^(cupboard|cabinet|cabinet-low|joinery|vanity-timber|drawer-box|drawer-side|unit-wood|chest-wood|nightstand|nightstand-plain|counter-front)$/, bench: /^(bench|bench-edge|counter|vanity-top|vanity-stone|bench-top|bench-stone|bench-cloth)$/,
  table: /^(table|table-top.*|table-edge|table-left|table-rim|table-far|top|round-top-.*|end-table-top|console-top|side-top)$/, shelves: /^(shelf|shelf-oak|shelf-board|shelf-back|shelf-back-lit)$/, books: /^(book-?\d+|book|spines-.*)$/,
  towels: /^(towel.*|rail-towel|terry)$/, doors: /^(door|door-\(.*|door-timber|room-door|garden-door|front-door)$/, 'massage table': /^(vinyl|cover)$/, robe: /^cloth-robe-/, clothes: /^cloth-dress-/,
  bath: /^(bath-white|bath-lining|bath-lip)$/, splashback: /^splash$/, fridge: /^(fridge|freezer-box)$/, vase: /^(vase|vase-dark|vase-\(.*)$/, basket: /^basket$/, pots: /^(pot|pot-\(.*|planter|crock)$/, leaves: /^(leaf|leaves|leaf-.*|.*-leaves-tones|console-leaf)$/,
  car: /^(car|car2|car-cover|car-cover-drawn)$/, grass: /^(lawn|front-lawn|front-lawn-tufts|grass|grass-tufts-.*|table-grass|far-grass)$/, house: /^(house|brick|brick-dark|brick-porch|cladding|render|render-b|bbq-render|upwall|upper-wall|n-wall|by-wing|p-wall\d?|ashlar|greywall)$/,
  roof: /^(roof-tiles|roof-cap|tile-red|tile-slate|slate|vroof|n-roof|p-roof|wing-roof)$/, umbrella: /^(umbrella|awning)$/, fence: /^(fence|paling|back-paling|fence-board|fence-side|fence-dark)$/, gate: /^gate$/, letterbox: /^letterbox$/,
  deck: /^deck$/, path: /^(path|driveway|paving|bbq-paving(-dry)?|slabs|lane)$/, road: /^(road|road-apart)$/, blossom: /^(blossom|petal|petal-bright|falling)$/,
}
// Where a model's own names mean something else.
const HERE = {
  'campus-cafe': { floor: /^stone$/, cupboards: /^panel$/, chair: /^ply$/ },
  'john-lucia-lounge': { sofa: /^teal(-front|-pipe|-seam)?$/, cushions: /^(mustard|mustard-pipe|ochre-pipe|plum|plum-seam|pillow|pillow-dark)$/, throw: /^yarn-/, table: /^(walnut|walnut-rim)$/, pillows: null, shelves: null },
  library: { chair: /^chair$/, table: /^top$/, cupboards: /^(case|panel)$/ },
  'food-court': { floor: /^floor$/, table: /^table$/, walls: /^(plaster|kitchen|mall-wall)$/ },
  'shopping-mall': { floor: /^floor$/, walls: /^(cream|pilaster|shop-wall)$/, table: null },
  university: { walls: null, floor: null, ceiling: null, table: null },
}
// Seen from outside, a room is only glimpsed through its window.
const INDOORS = new Set(['walls', 'floor', 'ceiling', 'sofa', 'rug', 'curtains', 'bed', 'pillows', 'sheets', 'headboard', 'cupboards', 'shelves', 'books', 'towels', 'throw', 'bath', 'splashback', 'fridge', 'robe', 'clothes', 'massage table'])

/** The words that fit a place, each with the material names it means. `names`: the place's material names. */
export function partsOf(id, names, outside = false) {
  const out = {}
  for (const word of new Set([...Object.keys(WORDS), ...Object.keys(HERE[id] || {})])) {
    if (outside && INDOORS.has(word)) continue
    const own = HERE[id]?.[word], re = own === undefined ? WORDS[word] : own
    const hits = re ? names.filter((n) => re.test(n)) : []
    if (hits.length) out[word] = hits
  }
  return out
}

/** What someone wears, by the material names of their model. */
export const WORN = { top: /^(knit|shirt|collar|top)$/, tee: /^(tee|teeband|neckband)$/, bottoms: /^(jeans|legs)$/, dress: /^(dress|dress-trim)$/, shoes: /^(boots|sneakers|shoes)$/, hair: /^hair$/ }
