"""Colours of the miniature blocks (sRGB hex), with roughness, metalness and glow. Taken by eye from the paintings: a wet, rainy
night in charcoal and violet greys with warm windows."""
M = {
    # ground
    'grass': ('#46592f', .95), 'road': ('#2b2b33', .32), 'line': ('#8d8c8a', .6), 'kerb': ('#77747a', .7), 'path': ('#66636a', .55),
    'paving': ('#5b5862', .4), 'cobble': ('#4a4149', .35), 'lane': ('#3c3a42', .4), 'drive': ('#55525a', .45), 'water': ('#2d5a66', .08),
    'plinth': ('#4a3530', .7), 'puddle': ('#2b2b33', .1), 'counter': ('#3a2a22', .6),
    # walls
    'render': ('#b7a78e', .85), 'render-grey': ('#8f8b8e', .85), 'render-tan': ('#a38c70', .85), 'brick': ('#6b5148', .9), 'brick-red': ('#7a4636', .9), 'brick-dark': ('#544c50', .85),
    'stone': ('#8d8782', .85), 'sand': ('#a97f56', .9), 'sand-dark': ('#83603f', .9), 'clad': ('#45424d', .45), 'timber': ('#5f4433', .75),
    'trim': ('#2a2930', .5), 'trim-light': ('#b3aca3', .7), 'frame': ('#222128', .5), 'door': ('#3c2620', .6),
    # roofs
    'roof-tile': ('#74433a', .6), 'roof-slate': ('#4c4d5c', .4), 'roof-home': ('#403f4a', .4), 'roof-flat': ('#4b4a52', .8),
    # metal and small things
    'iron': ('#1d1d23', .5), 'metal': ('#8d8f97', .35, .6), 'metal-dark': ('#3d3e46', .45, .4), 'tyre': ('#17171b', .9), 'table': ('#7a5a42', .5),
    'cloth-a': ('#4a4450', .9), 'cloth-b': ('#a89a88', .9), 'cloth-c': ('#6e4d46', .9),
    'car-a': ('#8d8f98', .25, .3), 'car-b': ('#2f3440', .25, .3), 'car-c': ('#7a2f2e', .25, .2), 'car-d': ('#c9c4bb', .3, .1),
    # plants
    'leaf': ('#5a7038', .95), 'leaf-b': ('#6a7f42', .95), 'leaf-dark': ('#3c5230', .95), 'leaf-dark-b': ('#465c36', .95),
    'leaf-gold': ('#8a7a3a', .95), 'leaf-gold-b': ('#9a8a48', .95), 'jacaranda': ('#8a74bd', .95), 'jacaranda-b': ('#9d8bcc', .95), 'trunk': ('#46362d', .95),
    # glass (dark, lit and glowing)
    'glass': ('#6f7c8c', .1), 'glass-roof': ('#3d475c', .08), 'win-dark': ('#23262f', .12),
}
GLOW = {   # colour, strength
    'win-warm': ('#ff9d45', 1.5), 'win-cool': ('#bcd2ea', 1.6), 'win-shop': ('#ffb268', 1.35), 'win-food': ('#e88f58', 1.0), 'win-glasswall': ('#e09a55', .8),
    'win-cafe': ('#ffa550', 1.5), 'lamp': ('#ff9a3c', 26.0), 'violet': ('#8560ff', 2.6), 'neon-pink': ('#ff5f7d', 6.0), 'neon-cool': ('#8fd0ff', 4.5),
    'neon-amber': ('#ffc489', 6.0), 'mall-sign': ('#e8dcff', 5.0), 'tail': ('#d8302c', 1.5),
}
