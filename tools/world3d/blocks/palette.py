"""Colours of the miniature blocks (sRGB hex), with roughness, metalness and glow. Taken by eye from the paintings: a wet, rainy
night in charcoal and violet greys with warm windows."""
M = {
    # ground
    'grass': ('#333d2b', .95), 'road': ('#2b2b33', .32), 'line': ('#8d8c8a', .6), 'kerb': ('#77747a', .7), 'path': ('#5c5960', .55),
    'paving': ('#5b5862', .4), 'cobble': ('#4a4149', .35), 'lane': ('#3c3a42', .4), 'drive': ('#55525a', .45), 'water': ('#28606c', .08),
    'carpark': ('#2b2b33', .4), 'pond': ('#1d2f38', .08), 'soil': ('#2c2420', .95),
    'plinth': ('#4a3530', .7), 'puddle': ('#2b2b33', .1), 'counter': ('#3a2a22', .6),
    # walls
    'render': ('#b7a78e', .85), 'render-grey': ('#8f8b8e', .85), 'render-tan': ('#a38c70', .85), 'brick': ('#6b5148', .9), 'brick-red': ('#7a4636', .9), 'brick-dark': ('#544c50', .85),
    'stone': ('#8d8782', .85), 'sand': ('#a97f56', .9), 'sand-dark': ('#83603f', .9), 'clad': ('#45424d', .45), 'timber': ('#5f4433', .75),
    'trim': ('#2a2930', .5), 'trim-light': ('#b3aca3', .7), 'frame': ('#222128', .5), 'door': ('#3c2620', .6),
    'fence': ('#3b322f', .75), 'room': ('#c4a27a', .9), 'awning': ('#5c3431', .8), 'awning-b': ('#33504c', .8),
    # roofs
    'roof-tile': ('#74433a', .6), 'roof-slate': ('#4c4d5c', .4), 'roof-home': ('#403f4a', .4), 'roof-flat': ('#4b4a52', .8),
    # metal and small things
    'iron': ('#1d1d23', .5), 'metal': ('#8d8f97', .35, .6), 'metal-dark': ('#3d3e46', .45, .4), 'tyre': ('#17171b', .9), 'table': ('#7a5a42', .5),
    'cloth-a': ('#4a4450', .9), 'cloth-b': ('#a89a88', .9), 'cloth-c': ('#6e4d46', .9), 'bike': ('#858993', .35, .4), 'bin': ('#2f4a3a', .6),
    'car-a': ('#8d8f98', .25, .3), 'car-b': ('#2f3440', .25, .3), 'car-c': ('#54302f', .25, .2), 'car-d': ('#a8a49d', .3, .1),
    # plants
    'leaf': ('#465736', .95), 'leaf-b': ('#526240', .95), 'leaf-dark': ('#2f4029', .95), 'leaf-dark-b': ('#384a30', .95),
    'leaf-gold': ('#6d6034', .95), 'leaf-gold-b': ('#7a6d3c', .95), 'jacaranda': ('#7c68ae', .95), 'jacaranda-b': ('#8f7dc0', .95), 'trunk': ('#3b2f29', .95),
    # glass (dark, lit and glowing)
    'glass': ('#6f7c8c', .1), 'glass-roof': ('#3d475c', .08), 'win-dark': ('#23262f', .12),
}
GLOW = {   # colour, strength
    'win-warm': ('#ff9d45', 1.5), 'win-cool': ('#bcd2ea', 1.6), 'win-shop': ('#ffb268', 1.35), 'win-store': ('#ffb268', 1.35), 'win-food': ('#e88f58', 1.0), 'win-glasswall': ('#e09a55', .8),
    'win-cafe': ('#ffa550', 1.5), 'lamp': ('#ff9a3c', 26.0), 'violet': ('#8560ff', 1.6), 'sky-lit': ('#a06f48', .5), 'bulb': ('#ffb45e', 5.0), 'room-light': ('#ffc78c', 5.0), 'neon-pink': ('#ff5f7d', 6.0), 'neon-cool': ('#8fd0ff', 4.5),
    'neon-amber': ('#ffc489', 6.0), 'mall-sign': ('#e8dcff', 5.0), 'tail': ('#d8302c', 1.5),
}
