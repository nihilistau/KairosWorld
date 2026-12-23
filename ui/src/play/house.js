// What each modelled place needs to be walked in: its ways out, places to be, and things to use.
// All in the model's own metres (y up). A model that carries its own marks (extras.kw, see
// tools/world3d/README.md) wins over what is written here, one door or tap at a time.
//
// exits: {to: {wall, at, size, kind, leaf, y}}. `at` is where along the wall the doorway is. `leaf`
// is the side the model's own door hangs from (-1 left, 1 right, as seen from inside the room); it is
// then cut out of the model and swings. Without `leaf` a door is built, or there is just an opening.
// spots: more places to be, or changes to the ones the model lists, by id (null drops one).

const DOOR = [0.82, 2.04]
const inside = (more) => ({ surface: 'wood', bed: { loops: { room: 0.8 }, echo: 0.14 }, ...more })

export const HOUSE = {
  'master-bedroom': inside({
    exits: { hallway: { wall: '-x', at: -0.2, size: DOOR, leaf: -1 }, ensuite: { wall: '-z', at: -1.75, size: DOOR, leaf: -1 } },
    spawn: [-1.2, 1.4, -0.7],
    spots: {
      bed: { kind: 'lie', x: 0.8, z: -1.2, yaw: 0, h: 0.6, does: ['sleep'], weight: -1.2, from: [-0.1, -0.6] }, 'bed-edge': { kind: 'sit', x: 1.1, z: -0.42, yaw: 0, h: 0.56, does: ['read', 'phone'] },
      window: { kind: 'lie', x: 1.75, z: -1.2, yaw: 0, h: 0.6, does: ['sleep'], weight: -1.2, from: [1.5, 0.2] }, stand: { x: 0.1, z: 0.7, yaw: 2.5, does: ['dance', 'phone'] },
      drawers: { kind: 'stand', x: -0.9, z: 1.75, yaw: 0, does: ['fold', 'laundry'] }, view: { kind: 'stand', x: 1.9, z: 0.5, yaw: Math.PI / 2, does: ['drink', 'phone'] },
    },
    things: [{ use: 'music', at: [-0.5, 0.95, 2.35], name: 'Put some music on' }, { use: 'book', at: [-0.3, 0.6, -1.75] }],
    light: [-0.15, 0.95, -2.1],
  }),
  ensuite: inside({
    surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 },
    exits: { 'master-bedroom': { wall: '+x', at: 1.92, size: [0.8, 2.04], leaf: -1 } },
    spawn: [0.2, 1.6, 0],
    spots: { vanity: { does: ['wash', 'clean'], starts: 'tap' }, shower: null, window: { does: ['phone'] } },
    things: [{ id: 'tap', use: 'tap', at: [-1.55, 1.02, -0.6], from: [-1.53, 0.98, -0.65], len: 0.15 }, { id: 'shower', use: 'shower', at: [1.0, 1.1, -2.3], from: [1.14, 2.16, -1.5], len: 2.1 }],
    light: [-1.5, 1.6, -0.6],
  }),
  hallway: inside({
    bed: { loops: { room: 0.8 }, echo: 0.24 },
    exits: {
      home: { wall: '+z', at: 0, size: [1, 2.18], leaf: -1, edge: 12.64 },
      'master-bedroom': { wall: '-x', at: 6.35, size: [0.9, 2.13], leaf: -1, edge: -1.28 }, 'guest-room': { wall: '-x', at: 1.15, size: [0.9, 2.13], leaf: -1, edge: -1.28 },
      'massage-room': { wall: '-x', at: -3.3, size: [0.86, 2.22], kind: 'open', edge: -1.2 }, 'main-bathroom': { wall: '-x', at: -7.12, size: [0.86, 2.22], kind: 'open', edge: -1.2 },
      'fourth-bedroom': { wall: '-x', at: -10.05, size: [0.9, 2.22], leaf: -1, edge: -1.28 },
      kitchen: { wall: '+x', at: -3.46, size: [0.94, 2.23], leaf: 1, edge: 1.28 }, 'lounge-room': { wall: '+x', at: 3.65, size: [0.9, 2.13], leaf: 1, edge: 1.28 },
      garage: { wall: '+x', at: 9.15, size: [0.9, 2.13], leaf: 1, edge: 1.28 }, laundry: { wall: '+x', at: -7.855, size: [1, 2.35], leaf: 1, edge: 0.98 },
    },
    spawn: [0, 10.6, 0],
    spots: { runner: { does: ['phone'] }, doorway: { does: ['phone', ''] }, pictures: { does: ['phone'] }, 'far-end': { does: [''] } },
    things: [{ use: 'book', at: [-0.9, 0.95, -1.4] }],
    light: [-0.96, 1.25, -1.9],
  }),
  'guest-room': inside({
    exits: { hallway: { wall: '-x', at: -0.3, size: DOOR, leaf: -1 } },
    spawn: [-1.4, 0.9, -0.8],
    spots: {
      bed: { kind: 'lie', x: 1.4, z: -0.6, yaw: 0, h: 0.58, does: ['sleep'], weight: -1.2, from: [0.2, 0.2] }, 'bed-edge': { kind: 'sit', x: 1.3, z: 0.33, yaw: 0, h: 0.55, does: ['read', 'phone'] },
      window: { kind: 'stand', x: 2.0, z: 1.1, yaw: Math.PI / 2, does: ['phone', 'drink'] },
    },
    light: [0.2, 0.95, -1.4],
  }),
  'massage-room': inside({
    exits: { hallway: { wall: '-x', at: -0.2, size: DOOR, leaf: -1 } },
    spawn: [-1.4, 0.8, -0.7],
    spots: {
      'table-edge': { kind: 'lie', x: 1.25, z: -0.35, yaw: 0, h: 0.72, does: ['sleep'], weight: -1.5, from: [0.45, 0.1] }, 'behind-table': { does: ['fold', 'laundry'] }, window: { does: ['phone'] },
      drawers: { kind: 'stand', x: -1.2, z: 1.15, yaw: 0, does: ['clean'], starts: 'music' },
    },
    things: [{ id: 'music', use: 'music', at: [-1.2, 0.9, 1.75] }, { use: 'candle', at: [0.25, 0.95, -1.8] }],
    light: [0.55, 1.1, -1.75],
  }),
  'fourth-bedroom': inside({
    exits: { hallway: { wall: '-x', at: -0.4, size: DOOR, leaf: -1 } },
    spawn: [-1.4, 0.8, -0.8],
    spots: { mat: { kind: 'stand', x: 0.9, z: -0.25, yaw: 0.5, does: ['dance'] }, easel: { does: ['clean'] }, window: { does: ['phone'] } },
    light: [0.65, 0.6, -1.4],
  }),
  'main-bathroom': inside({
    surface: 'tile', wet: true, bed: { loops: { room: 0.6 }, echo: 0.34 },
    exits: { hallway: { wall: '-x', at: 0.75, size: [0.8, 2.04], leaf: -1 } },
    spawn: [-1.4, 0.7, -1.1],
    spots: { bath: null, beside: null, basin: { does: ['wash', 'clean'], starts: 'tap' }, window: { does: ['phone'] } },
    things: [{ id: 'tap', use: 'tap', at: [1.05, 1.06, 1.65], from: [1.12, 1.04, 1.63], len: 0.16 }, { id: 'bath', use: 'bath', at: [1.15, 0.85, -1.55], from: [1.12, 0.66, -1.42], len: 0.18, steam: [1.1, 0.6, -0.95] }],
    light: [-0.4, 0.6, -1.15],
  }),
  garage: inside({
    surface: 'concrete', bed: { loops: { room: 0.7, rainInside: 0.6 }, echo: 0.3 },
    exits: { hallway: { wall: '+x', at: -0.95, size: [0.84, 2.04], leaf: -1, edge: 2.9 } },
    spawn: [2.2, 1.2, 0], blocks: [[-1, 1.2, -2.6, 2.85]],
    spots: { bench: { does: ['fix', 'clean'] }, car: { does: ['clean', 'phone'] } },
    light: [-2.4, 1.3, 2.2],
  }),
  kitchen: inside({
    surface: 'tile', bed: { loops: { room: 0.7, fridge: 0.6 } },
    exits: { hallway: { wall: '-x', at: 1.4, size: [0.86, 2.08] }, 'lounge-room': { wall: '+z', at: -0.8, size: [1.5, 2.2], kind: 'bi' }, patio: { wall: '+x', at: 2.46, size: [0.76, 2.1], glass: true } },
    spawn: [-1.6, 1.9, -0.6],
    spots: {
      stool: { does: ['coffee', 'phone', 'drink', 'eat'] }, hob: { does: ['cook'], starts: 'stove', yaw: Math.PI, x: 1.02, z: -1.68 }, sink: { does: ['wash', 'clean'], starts: 'tap', yaw: Math.PI / 2, x: 1.98, z: -0.86 }, 'island-end': { does: ['chop', 'phone'] },
      machine: { kind: 'stand', x: 1.78, z: 0.05, yaw: -Math.PI / 2, does: ['coffee'], starts: 'coffee' }, 'stool-2': { kind: 'stool', x: 0.24, z: 0.98, yaw: 3.0, h: 0.66, does: ['eat', 'drink', 'phone'] },
      table: { kind: 'stool', x: -1.38, z: -0.6, yaw: -1.1, h: 0.62, does: ['eat', 'read', 'phone'] }, 'table-2': { kind: 'stool', x: -2.52, z: -0.08, yaw: 1.2, h: 0.62, does: ['eat', 'read', 'phone'] },
    },
    things: [{ id: 'tap', use: 'tap', at: [2.8, 1.12, -0.86], from: [2.715, 1.16, -0.93], len: 0.22 }, { id: 'stove', use: 'stove', at: [1.02, 0.95, -2.3], from: [1.33, 0.955, -2.5], r: 0.055 }, { id: 'coffee', use: 'coffee', at: [0.9, 1.15, 0.03], from: [0.825, 1.1, 0.02], len: 0.12 }],
    light: [0.55, 1.75, 0.15],
  }),
  laundry: inside({
    surface: 'wood', bed: { loops: { room: 0.7, rainInside: 0.5 }, echo: 0.24 },
    exits: { hallway: { wall: '-x', at: 1.91, size: [0.9, 2.1], leaf: -1, edge: -2.98 }, backyard: { wall: '+x', at: -1.32, size: [0.62, 2.04], kind: 'open', edge: 2.94 } },
    spawn: [-1.9, 1.5, -0.9],
    spots: { machines: { does: ['fold', 'laundry'], starts: 'washer', yaw: Math.PI, x: 1.1 }, door: { does: ['phone'], x: 2.1, z: 0.1, yaw: Math.PI / 2 }, counter: { does: ['fold', 'laundry'], x: 0.1, z: -1.4, yaw: Math.PI }, sink: { kind: 'stand', x: -0.7, z: -1.4, yaw: Math.PI, does: ['wash', 'clean'], starts: 'tap' } },
    things: [{ id: 'tap', use: 'tap', at: [-0.72, 1.05, -2.3], from: [-0.51, 1.09, -2.36], len: 0.16 }, { id: 'washer', use: 'washer', at: [0.76, 0.55, -1.83] }],
    light: [0.7, 1.4, -2.3],
  }),
  'lounge-room': inside({
    bed: { loops: { room: 1, rainInside: 0.5 } },
    exits: { hallway: { wall: '-x', at: 1.75, size: [0.86, 2.08] }, kitchen: { wall: '-x', at: -1.2, size: [1.5, 2.2], kind: 'bi' }, patio: { wall: '+x', at: 1.02, size: [1.62, 2.34], kind: 'slide', edge: 2.79 } },
    spawn: [-2.0, 2.4, -0.7],
    spots: {
      sofa: { x: -0.35, z: -1.0, yaw: 0, does: ['tv', 'read', 'drink'] }, 'sofa-end': { x: 0.75, z: -1.0, yaw: 0, does: ['tv', 'phone', 'read'] }, doors: { does: ['drink', 'phone'] }, bookshelf: { does: ['read', 'browse'], yaw: Math.PI, x: 1.7, z: -2.6 },
      armchair: { kind: 'sit', x: 1.72, z: 2.45, yaw: -2.5, h: 0.44, does: ['read', 'phone', 'drink'] }, rug: { kind: 'stand', x: 0.2, z: 1.7, yaw: 2.6, does: ['dance'], starts: 'music', weight: -0.8 },
    },
    things: [{ id: 'music', use: 'music', at: [1.1, 0.95, -3.2] }, { use: 'glass', at: [-0.62, 0.52, 0.36] }, { use: 'book', at: [0.2, 0.48, 0.5] }],
    screen: { x: -0.35, y: 1.17, z: 3.4, yaw: Math.PI, w: 1.32, h: 0.75 },
    light: [-1.38, 1.15, -1.9],
  }),
  patio: {
    out: true, surface: 'deck', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.8, crickets: 0.4 }, echo: 0.02 },
    exits: { 'lounge-room': { wall: '-x', at: 1.78, size: [1.66, 2.3], kind: 'slide', edge: -2.92 }, kitchen: { wall: '-x', at: -1.78, size: [0.8, 2.12], glass: true, edge: -2.92 }, 'bbq-area': { wall: '-z', at: 1.7 }, backyard: { wall: '+z', at: -0.4 } },
    spawn: [0.6, 3.0, 0.2], blocks: [[-3.7, -2.88, -4.3, 4.3]], edges: { '+x': [-4.25, 4.25, 3.05], '+z': [-3, 3, 4.3] },
    spots: { sofa: { does: ['read', 'drink', 'phone'] }, chair: { does: ['read', 'phone'] }, deck: { does: ['phone', 'drink'] }, table: { does: ['drink'] } },
    things: [{ use: 'book', at: [-0.7, 0.45, 0.0] }],
    light: [0, 2.5, -1],
  },
  'bbq-area': {
    out: true, surface: 'concrete', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.7, crickets: 0.4 }, echo: 0.02 },
    exits: { patio: { wall: '+z', at: 2.6, edge: 3.5 }, pool: { wall: '-x', at: 1.2 } },
    spawn: [-1.4, 2.6, -0.4], blocks: [[4.68, 5.5, -3.4, 3.6]], edges: { '-x': [-3.2, 3.5, 4.8], '+z': [-4.75, 4.75, 3.55] },
    spots: {
      barbecue: { kind: 'stand', x: 0.82, z: -1.2, yaw: Math.PI, does: ['cook'], starts: 'grill' }, table: { does: ['eat', 'drink'] }, 'by-the-pool': { does: ['phone'], yaw: Math.PI }, 'near-table': { does: ['drink', 'phone'] },
      'table-2': { kind: 'sit', x: 1.72, z: -0.55, yaw: 0, h: 0.47, does: ['eat', 'drink', 'phone'] }, 'table-3': { kind: 'sit', x: 0.75, z: 1.3, yaw: Math.PI, h: 0.47, does: ['eat', 'drink'] },
    },
    things: [{ id: 'grill', use: 'bbq', at: [0.82, 0.95, -1.75], from: [0.82, 0.97, -2.05], r: 0.32 }],
    light: [1.1, 0.95, 0.45],
  },
  backyard: {
    out: true, surface: 'grass', wet: true, bed: { loops: { rainOutside: 0.5, city: 0.6, crickets: 0.8 }, echo: 0.02 },
    exits: { laundry: { wall: '-z', at: -2.1, size: [0.98, 2.12], kind: 'open', edge: -2.16 }, patio: { wall: '+z', at: -2.0, edge: 4.95, size: [1.5, 2.4] }, pool: { wall: '+z', at: 1.4, edge: 4.95 } },
    spawn: [1.6, 3.2, 0.4], edges: { '+z': [-2.7, 3.8, 5.05] },
    spots: { path: { does: ['phone'] }, lawn: { does: ['drink', 'phone'] }, 'by-the-fence': { does: ['garden'] }, frangipani: { does: ['garden'] } },
    light: [3.6, 0.9, 1],
  },
  pool: {
    out: true, surface: 'tile', wet: true, bed: { loops: { pool: 1, rainOutside: 0.5, crickets: 0.4, city: 0.5 }, echo: 0.02 },
    exits: { backyard: { wall: '+z', at: 2.2, edge: 4.95 }, 'bbq-area': { wall: '+z', at: -5.4, edge: 4.95 } },
    spawn: [2.1, 3.4, 0.5], edges: { '+z': [-9.4, 3.5, 5.05] }, blocks: [[-3.75, 0.6, -3.65, 4.36], [3.44, 4.4, -6, 5.1]], ends: [[3.5, 11, 5.0]],
    spots: {
      lounger: { x: -5.3, z: 1.4, h: 0.34, does: ['read', 'phone', 'drink'], from: [-4.4, 0.7] }, poolside: { does: ['phone', 'drink'] }, water: { kind: 'float', x: -1.6, z: 0.6, yaw: -0.75, h: -0.14, does: ['swim'], weight: -1, from: [1.3, 0.6] },
      'water-2': { kind: 'float', x: -0.9, z: -1.6, yaw: 0.6, h: -0.14, does: ['swim'], weight: -1.2, from: [1.3, -1.6] }, deck: { does: ['drink', 'phone'] },
    },
    things: [{ use: 'splash', at: [0.45, 0.05, 1.6] }],
    light: [0.4, 0.9, -5.4],
  },
  home: {
    out: true, surface: 'concrete', wet: true, bed: { loops: { rainOutside: 0.7, city: 1.2, crickets: 0.3 }, echo: 0.02 },
    exits: { hallway: { wall: '-z', at: 0.29, size: [0.82, 2.02], leaf: -1, edge: -5.25, y: 0.306 } },
    // The street goes on past the drive; every other way leads along it.
    ways: [{ wall: '+x', at: 5.2, edge: 9.2 }, { wall: '-x', at: 5.2, edge: -9.2 }, { wall: '+z', at: 0, edge: 7.6 }, { wall: '+z', at: 5, edge: 7.6 }, { wall: '+z', at: -5, edge: 7.6 }],
    spawn: [-1.6, 5.2, 0.1], edges: { '+z': [-14, 14, 7.8] }, bounds: [-9.4, 9.4, -5.3, 7.7],
    steps: [{ minX: -0.84, maxX: 1.0, minZ: -5.2, maxZ: -3.98, y: 0.306 }, { minX: -0.84, maxX: 1.0, minZ: -3.98, maxZ: -3.72, y: 0.15 }],
    spots: { drive: { does: ['phone'] }, porch: { x: 0.8, z: -4.5, y: 0.306, does: ['phone'] }, kerb: { does: ['phone', ''] } },
    light: [2.4, 2.2, 1.3],
  },
}
