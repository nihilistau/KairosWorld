// What each modelled place needs beyond its own marks (extras.kw, see tools/world3d/README.md), which
// say where the ways out are, what moves, what can be used and where to sit.
// All in the model's own metres (y up).
//
// spots: more places to be, or changes to the ones the model lists, by id (null drops one).
// uses: more about a marked thing, by its part or name: where water or flame starts (`from`), how far
// it falls (`len`), an `id` for spots that start it (null drops one). things: what no mark speaks of.
// ways: where the ways out go that a model has no mark for: {wall, at, edge, size, kind}.

const inside = (more) => ({ surface: 'wood', bed: { loops: { room: 0.8 }, echo: 0.14 }, ...more })

export const HOUSE = {
  'master-bedroom': inside({
    spawn: [-1.2, 1.4, -0.7],
    spots: {
      sleep: { kind: 'lie', x: 0.8, z: -1.2, yaw: 0, h: 0.66, does: ['sleep'], weight: -1.2, from: [-0.1, -0.6] }, 'sleep-2': { kind: 'lie', x: 1.75, z: -1.2, yaw: 0, h: 0.66, does: ['sleep'], weight: -1.2, from: [1.5, 0.2] },
      bed: { does: ['read', 'phone'], from: [-0.1, -0.6] }, window: { does: ['phone', 'read'] }, stand: { does: ['dance', 'phone'] },
      drawers: { kind: 'stand', x: -0.9, z: 1.75, yaw: 0, does: ['fold', 'laundry'] }, view: { kind: 'stand', x: 1.9, z: 0.5, yaw: Math.PI / 2, does: ['drink', 'phone'] },
    },
    things: [{ id: 'music', use: 'music', at: [-0.5, 0.95, 2.35] }],
  }),
  ensuite: inside({
    surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 },
    spawn: [0.2, 1.6, 0],
    spots: { vanity: { does: ['wash', 'clean'], starts: 'tap' }, shower: null, bench: null, window: { does: ['phone'] } },
    uses: { 'tap-basin': { id: 'tap', from: [-1.53, 0.98, -0.65], len: 0.15 }, 'slider-shower': { id: 'shower', at: [1.0, 1.1, -2.3], from: [1.14, 2.16, -1.5], len: 2.1 } },
  }),
  hallway: inside({
    bed: { loops: { room: 0.8 }, echo: 0.24 },
    spawn: [0, 10.6, 0],
    spots: { runner: { does: ['phone'] }, doorway: { does: ['phone', ''] }, pictures: { does: ['phone'] }, 'far-end': { does: [''] } },
  }),
  'guest-room': inside({
    spawn: [-1.4, 0.9, -0.8],
    spots: { sleep: { kind: 'lie', x: 1.4, z: -0.6, yaw: 0, h: 0.62, does: ['sleep'], weight: -1.2, from: [0.2, 0.2] }, bed: { does: ['read', 'phone'], from: [0.2, 0.2] }, window: { does: ['phone', 'drink'] } },
  }),
  'massage-room': inside({
    spawn: [-1.4, 0.8, -0.7],
    spots: {
      table: { kind: 'lie', x: 1.25, z: -0.35, yaw: 0, h: 0.66, does: ['sleep'], weight: -1.5, from: [0.45, 0.1] }, 'behind-table': { does: ['fold', 'laundry'] }, window: { does: ['phone'] },
      drawers: { kind: 'stand', x: -1.2, z: 1.15, yaw: 0, does: ['clean'], starts: 'music' },
    },
    things: [{ id: 'music', use: 'music', at: [-1.2, 0.9, 1.75] }],
  }),
  'fourth-bedroom': inside({
    spawn: [-1.4, 0.8, -0.8],
    spots: { mat: { kind: 'stand', x: 0.9, z: -0.25, yaw: 0.5, does: ['dance'] }, easel: { does: ['clean'] }, window: { does: ['phone'] } },
  }),
  'main-bathroom': inside({
    surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 },
    spawn: [-1.4, 0.7, -1.1],
    spots: { bath: null, beside: null, basin: { does: ['wash', 'clean'], starts: 'tap' }, window: { does: ['phone'] } },
    uses: { 'tap-basin': { id: 'tap', from: [1.12, 1.04, 1.63], len: 0.16 }, 'tap-bath': { from: [1.12, 0.66, -1.42], len: 0.18, steam: [1.1, 0.6, -0.95] } },
  }),
  garage: inside({
    surface: 'concrete', bed: { loops: { room: 0.7, rainInside: 0.6 }, echo: 0.3 },
    spawn: [2.2, 1.2, 0], blocks: [[-1, 1.2, -2.6, 2.85]], clears: [[-2.1, 1.4, -3.5, -2.88]],
    uses: { 'shutter-home': { on: true } },
    spots: { bench: { does: ['fix', 'clean'] }, car: { does: ['clean', 'phone'] } },
  }),
  kitchen: inside({
    surface: 'tile', bed: { loops: { room: 0.7, fridge: 0.6 } },
    spawn: [-1.6, 1.9, -0.6],
    spots: {
      stool: { does: ['coffee', 'phone', 'drink', 'eat'] }, hob: { does: ['cook'], starts: 'stove', yaw: Math.PI, x: 1.02, z: -1.68 }, sink: { does: ['wash', 'clean'], starts: 'tap', yaw: Math.PI / 2, x: 1.98, z: -0.86 }, 'island-end': { does: ['chop', 'phone'] },
      machine: { kind: 'stand', x: 1.78, z: 0.05, yaw: -Math.PI / 2, does: ['coffee'], starts: 'coffee' }, 'stool-2': { kind: 'stool', x: 0.24, z: 0.98, yaw: 3.0, h: 0.66, does: ['eat', 'drink', 'phone'] },
      table: { kind: 'stool', x: -1.38, z: -0.6, yaw: -1.1, h: 0.62, does: ['eat', 'read', 'phone'] }, 'table-2': { kind: 'stool', x: -2.52, z: -0.08, yaw: 1.2, h: 0.62, does: ['eat', 'read', 'phone'] },
    },
    uses: { 'tap-sink': { id: 'tap', from: [2.715, 1.16, -0.93], len: 0.22 }, stove: { from: [1.33, 0.955, -2.5], r: 0.055 }, coffee: { from: [0.825, 1.1, 0.02], len: 0.12 } },
  }),
  laundry: inside({
    bed: { loops: { room: 0.7, rainInside: 0.5 }, echo: 0.24 },
    spawn: [-1.9, 1.5, -0.9],
    spots: { machines: { does: ['fold', 'laundry'], starts: 'washer', yaw: Math.PI, x: 1.1 }, door: { does: ['phone'], x: 2.1, z: 0.1, yaw: Math.PI / 2 }, counter: { does: ['fold', 'laundry'], x: 0.1, z: -1.4, yaw: Math.PI }, sink: { kind: 'stand', x: -0.7, z: -1.4, yaw: Math.PI, does: ['wash', 'clean'], starts: 'tap' } },
    uses: { 'tap-sink': { id: 'tap', from: [-0.51, 1.09, -2.36], len: 0.16 }, 'washer-left': { id: 'washer' } },
  }),
  'lounge-room': inside({
    bed: { loops: { room: 1, rainInside: 0.5 } },
    spawn: [-2.0, 2.4, -0.7],
    spots: {
      sofa: { x: -0.35, z: -1.0, yaw: 0, does: ['tv', 'read', 'drink'] }, 'sofa-end': { x: 0.75, z: -1.0, yaw: 0, does: ['tv', 'phone', 'read'] }, doors: { does: ['drink', 'phone'] }, bookshelf: { does: ['read', 'browse'], yaw: Math.PI, x: 1.7, z: -2.6 },
      armchair: { does: ['read', 'phone', 'drink'] }, rug: { kind: 'stand', x: 0.2, z: 1.7, yaw: 2.6, does: ['dance'], starts: 'music', weight: -0.8 },
    },
    things: [{ id: 'music', use: 'music', at: [1.1, 0.95, -3.2] }],
    screen: { x: -0.35, y: 1.17, z: 3.4, yaw: Math.PI, w: 1.32, h: 0.75 },
  }),
  patio: {
    out: true, surface: 'deck', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.8, crickets: 0.4 }, echo: 0.02 },
    spawn: [0.6, 3.0, 0.2],
    spots: { sofa: { does: ['read', 'drink', 'phone'] }, chair: { does: ['read', 'phone'] }, deck: { does: ['phone', 'drink'] }, table: { does: ['drink'] } },
  },
  'bbq-area': {
    out: true, surface: 'concrete', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.7, crickets: 0.4 }, echo: 0.02 },
    spawn: [-1.4, 2.6, -0.4],
    spots: {
      barbecue: { x: 0.82, z: -1.2, yaw: Math.PI, does: ['cook'], starts: 'grill' }, table: { x: 1.08, does: ['eat', 'drink'] }, 'by-the-pool': { does: ['phone'], yaw: Math.PI }, 'near-table': { does: ['drink', 'phone'] },
      'far-chair-right': { yaw: 0, does: ['eat', 'drink', 'phone'] }, 'chair-left': { yaw: Math.PI, does: ['eat', 'drink'] }, 'chair-right': { yaw: Math.PI, does: ['eat', 'drink', 'phone'] }, pool: null, bench: null,
    },
    uses: { 'bbq-lid': { id: 'grill', from: [0.82, 0.97, -2.05], r: 0.32 } },
    light: [1.1, 0.95, 0.45],
  },
  backyard: {
    out: true, surface: 'grass', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.6, crickets: 0.8 }, echo: 0.02 },
    spawn: [1.6, 3.2, 0.4],
    spots: { path: { does: ['phone'] }, lawn: { does: ['drink', 'phone'] }, 'by-the-fence': { does: ['garden'] }, frangipani: { does: ['garden'] } },
  },
  pool: {
    out: true, surface: 'tile', wet: true, bed: { loops: { pool: 1, rainOutside: 0.5, crickets: 0.4, city: 0.5 }, echo: 0.02 },
    spawn: [2.1, 3.4, 0.5], bounds: [-8.2, 3.5, -5, 8.4], blocks: [[-3.75, 0.6, -3.65, 4.36]],
    spots: {
      lounger: { does: ['read', 'phone', 'drink'] }, 'near-lounger': { yaw: Math.PI / 2, does: ['read', 'phone', 'drink'] }, poolside: { does: ['phone', 'drink'] }, water: { yaw: -0.75, does: ['swim'], weight: -1, from: [1.3, 0.6] },
      'water-2': { kind: 'float', x: -0.9, z: -1.6, yaw: 0.6, h: -0.14, does: ['swim'], weight: -1.2, from: [1.3, -1.6] }, deck: { does: ['drink', 'phone'] },
    },
    things: [{ use: 'splash', at: [0.45, 0.05, 1.6] }],
  },
  home: {
    out: true, surface: 'concrete', wet: true, bed: { loops: { rainOutside: 0.7, city: 1.2, crickets: 0.3 }, echo: 0.02 },
    // The street goes on past the drive; every way but the house leads along it.
    ways: [{ wall: '+x', at: 5.2, edge: 9.2 }, { wall: '-x', at: 5.2, edge: -9.2 }, { wall: '+z', at: 0, edge: 7.6 }, { wall: '+z', at: 5, edge: 7.6 }, { wall: '+z', at: -5, edge: 7.6 }],
    spawn: [-1.6, 5.2, 0.1], bounds: [-9.4, 9.4, -5.3, 7.7],
    steps: [{ minX: -0.84, maxX: 1.0, minZ: -5.2, maxZ: -3.98, y: 0.306 }, { minX: -0.84, maxX: 1.0, minZ: -3.98, maxZ: -3.72, y: 0.15 }],
    spots: { drive: { does: ['phone'] }, porch: { x: 0.8, z: -4.5, y: 0.306, does: ['phone'] }, kerb: { does: ['phone', ''] } },
  },
}
