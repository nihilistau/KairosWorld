"""John: mid twenties, 1.85 m, tousled dark-blond hair, stubble, easy half-smile."""

HEIGHT = 1.85
HEAD = 0.238          # chin to crown
BODY = dict(gender="male", muscle=0.72, weight=0.48, height=0.6, proportions=0.8, race=(1, 0, 0))

SKIN = dict(skin="bd9a89", light="dabdab", warm="b06553", deep="6c4637", lip="a86e69", lip_up=0.86, lid="a87560", lid_amount=0.3, lid_light=0.5, blush=0.3, cords=1.0, contour=0.36, hollow=0.6, cheek_light=0.7, nose=0.85, ridge=1.0, far=0.9, fold=0.6, fold_far=0.6, tuck=0.7,
            wet=0.3, liner=0.5, liner_low=0.35, eye_shade=0.7, eye_far=0.5, wing=0.0, crease=0.7, brow="2a1d16", brow_edge=2.6, brow_shade=0.85, brow_reach=(0.02, 0.85), iris="2b2f33", iris_in="50565b", iris_size=0.36, glint=(-0.02, 0.12),
            stubble=1.0, beard_base=0.30, beard_dark=1.0, beard="2e1f16", beard_shadow="7a553f", lash_length=0.6, lash_long=0.7, lashes=26, lash_width=0.8)

SHOULDERS = [((0.115, -0.024, -0.020), 0.050, (0, -0.018, 0))]        # the neck stands clear of them
MANNER = dict(stand="pockets", weight=1, talk="wide", lean="pocket", sit="forward", lounge="laced", tilt=4, belly=0.135, knees=0.09, lap=0.110, loose=0.022, ease=0.8)

FACE_TWEAK = {"*eyeBlink": -0.13, "head-oval": 0.15, "mouth-upperlip-volume-decr": -0.35, "nose-point-width-decr": 0.2}
SCULPT = [("lobe.L", (0, -14, 6), 24, (-8, 0, 0)), ("lobe.L", (-8, -30, 30), 20, (-3, 0, 0)), ("mouth.L", (24, 16, -22), 11, (-2, 0, -1))]
HAIRLINE = [(0, 62), (20, 64), (35, 59), (50, 45), (62, 20), (71, -6), (78, -26), (88, -24), (95, 4), (110, 6), (122, -24), (150, -58), (180, -64)]
HAIR = dict(scalp="4a3321", rough=0.6, feather=0.010, scalp_cover=0.9)


UP, FALL = (.010, .024, .030, .030, .028), (.020, .018, .012, .007, .005)
LOCKS = [   # over the portrait: points (its pixels), height above the skin along the lock, how many strips, how far they spread, strip width
    # from the whorl over the top to his right, the tips flicking out
    ([(505, 186), (500, 162), (478, 146), (448, 138), (418, 136), (392, 133)], UP, 4, .0065, .0048),
    ([(500, 186), (468, 160), (430, 147), (390, 147), (350, 157), (318, 168), (294, 184), (276, 202)], UP, 5, .0078, .0052),
    ([(490, 180), (450, 155), (400, 139), (360, 140), (331, 148), (314, 141)], UP, 5, .0065, .0052),
    ([(482, 172), (440, 160), (395, 156), (350, 163), (310, 160), (287, 148)], UP, 5, .0078, .0052),
    ([(472, 186), (430, 172), (385, 176), (340, 177), (304, 172), (272, 182)], UP, 5, .0078, .0052),
    ([(452, 200), (425, 182), (390, 180), (350, 194), (312, 200), (281, 189), (262, 194)], UP, 5, .0078, .0052),
    ([(442, 206), (410, 189), (370, 192), (335, 208), (300, 221), (268, 217), (238, 213)], UP, 5, .0078, .0052),
    ([(432, 212), (400, 195), (370, 201), (340, 220), (306, 233), (275, 226), (254, 212)], UP, 5, .0078, .0048),
    ([(426, 215), (395, 200), (368, 212), (345, 235), (310, 247), (275, 240), (258, 222)], UP, 5, .0078, .0048),
    ([(420, 218), (390, 204), (365, 221), (345, 245), (315, 262), (280, 262), (246, 253), (228, 242)], UP, 5, .0078, .0048),
    ([(410, 221), (381, 211), (362, 229), (345, 255), (320, 272), (288, 276), (256, 268)], (.014, .022, .020, .020, .022, .024), 7, .0105, .0034),
    ([(400, 224), (378, 216), (362, 236), (350, 262), (330, 283), (303, 292), (274, 292)], (.012, .018, .016, .014, .018, .022), 6, .0088, .0032),
    # let fall on the forehead
    ([(402, 207), (378, 219), (370, 245), (378, 268), (392, 280), (404, 281)], FALL, 3, .0026, .0028),
    ([(390, 210), (368, 225), (364, 250), (371, 275), (386, 295)], FALL, 3, .0026, .0026),
    ([(376, 222), (362, 245), (349, 275), (330, 298)], FALL, 3, .0039, .0028),
    ([(450, 158), (468, 178), (478, 205), (476, 232), (462, 253)], FALL, 3, .0029, .0030),
    ([(470, 192), (483, 215), (488, 240), (482, 264), (470, 282)], FALL, 3, .0023, .0026),
    # the curl in the middle and what breaks away to his left
    ([(418, 134), (430, 150), (440, 172), (438, 194), (427, 214), (421, 224)], (.030, .030, .026, .020, .012), 7, .0070, .0032),
    ([(424, 134), (446, 156), (456, 180), (456, 206), (450, 222)], (.030, .028, .024, .016, .010), 6, .0070, .0032),
    ([(438, 140), (466, 160), (482, 186), (486, 206)], (.028, .026, .020, .012), 6, .0088, .0032),
    ([(502, 194), (482, 206), (493, 228), (516, 243), (540, 250), (554, 264)], (.010, .016, .014, .012, .012), 7, .0088, .0032),
    ([(506, 194), (520, 214), (536, 235), (549, 256), (556, 278)], (.010, .016, .015, .014), 7, .0105, .0032),
    ([(510, 188), (540, 195), (561, 215), (572, 233), (594, 228)], (.010, .018, .020, .022), 6, .0088, .0032),
    ([(512, 185), (540, 181), (562, 197), (576, 217)], (.010, .020, .022, .024), 6, .0070, .0029),
    ([(514, 190), (544, 205), (562, 235), (572, 262), (579, 288), (587, 299)], (.010, .016, .016, .015, .016), 6, .0105, .0032),
    ([(500, 206), (511, 236), (525, 266), (541, 292), (550, 318)], (.008, .012, .010, .008), 6, .0088, .0029),
    # his right side, hanging over the temple
    ([(352, 232), (316, 256), (285, 260), (256, 266), (240, 282)], (.018, .020, .022, .024), 6, .0088, .0032),
    ([(330, 262), (300, 276), (272, 284), (244, 302)], (.012, .016, .018, .020), 6, .0088, .0032),
    ([(324, 276), (296, 292), (272, 310), (254, 328)], (.010, .014, .016, .018), 6, .0088, .0032),
    ([(320, 290), (299, 312), (283, 336), (268, 362)], (.008, .011, .013, .014), 6, .0088, .0029),
    ([(317, 302), (305, 330), (298, 356), (290, 382)], (.006, .009, .010, .011), 6, .0070, .0029),
    # single hairs against the light
    ([(420, 142), (426, 126), (414, 114)], .032, 1, .001, .0018), ([(374, 146), (362, 130), (346, 138)], .032, 1, .001, .0018),
    ([(508, 182), (511, 160), (500, 138)], .024, 2, .002, .0022), ([(512, 182), (530, 172), (550, 169)], .022, 2, .002, .0022), ([(310, 166), (282, 164), (272, 180)], .032, 1, .001, .0018)]


def hair(head):
    """Tousled dark blond: from a whorl on his left it is pushed over to his right and forward; short, darker sides."""
    import numpy as np
    from . import hair as H, tresses as T
    from .crop import crop
    K = crop(head, HAIRLINE, ("5e4633", "5e4530", "b08a5e", "ecca98"), whorl=(0.040, 0.030), lean=(-1.0, 0.0, 0.35), top=(0.058, 0.088), sides=(0.012, 0.022), volume=0.019,
             flank=0.005, front=0.008, kick=0.008, tousle=0.24, turn=0.6, forehead=0.0, lift=0.45, seed=5, gap=0.0118)
    T.drawn(K, LOCKS, (H.linear("4c3625"), H.linear("bb9264"), H.linear("f4d6a4"), H.linear("fbeacb"), 0.45), np.random.default_rng(4), long=0.062, step=0.0105, wave=0.0055, start=-0.06, hollow=0.62, tips=0.85, close=0.95, flick=0.007, singles=3)
    return K.part()


def outfit(b, stage, dresser, shirt, tee, denim, light, stitch, shoe, shoe_colours, cuff=1.52, watch=False, scoop=0.022, seed=2, button="6e6452"):
    """A tee under an open shirt with a collar and turned-up sleeves, jeans, shoes. (The player dresses the same way.)"""
    import numpy as np
    from . import clothes as C, folds as F, wardrobe as W
    from .shoes import shaft, shoes
    m = C.Measures(b); hip = m.hip
    pair, sole, leather = shoes(b, shoe, *shoe_colours)
    D = dresser(sole)
    waist, hem, tee_hem, shirt_hem = hip + 0.075, 0.105 if shoe == "sneaker" else 0.095, hip - 0.030, hip - 0.075
    j = C.jeans(b, waist, hem, ease=(0.009, 0.013, 0.016), smooth=14).fine(0.0095, C.leg_cut(0.055)); y = j.rest[:, 1]
    jd = D.drape(j, "jeans", 0.05 * W.smooth(waist - 0.05, waist - 0.02, y) + 0.015 * W.smooth(hem + 0.05, hem + 0.01, y), thick=0.006 + 0.006 * W.smooth(0.17, 0.10, y), bend=0.07, cling=1.5)
    line = dict(drop=0.004, scoop=scoop)
    t = C.top(b, tee_hem, 0.35, ease=0.011, sleeve_ease=0.006, smooth=24, fall=0.8, **line).fine(0.0095, C.cloth_cut(body=0.03, girth=0.04))
    td = D.drape(t, "tee", 0.3 * np.clip(1 - C.neck_line(m, t.rest, **line) / 0.02, 0, 1) * (t.arm < 0.5) + 0.03 * (t.arm > 0.5), thick=0.006 + C.lap(t, j, 0.006), bend=0.03, cling=2.0)
    s = C.overshirt(b, shirt_hem, cuff, ease=0.019, sleeve_ease=0.017, smooth=26).fine(0.0095, C.cloth_cut(sleeve=0.20, body=0.05, girth=0.08))
    gap = np.abs(s.cut[:, 0]) - C.opening(m, s.cut); edge = (s.arm < 0.5) * (s.cut[:, 2] > m.neck[2]) * W.smooth(0.045, 0.030, gap)
    near = C.neck_line(m, s.rest, 0.004); sl = m.sleeve(s.rest)
    hold = 0.15 * np.clip(1 - near / 0.03, 0, 1) * (s.arm < 0.5) + 0.004 * W.smooth(cuff - 0.10, cuff - 0.03, sl) * (s.arm > 0.5)
    sd = D.drape(s, "shirt", hold, thick=0.0125 - 0.004 * W.smooth(0.4, 0.6, s.arm), bend=0.035 + 0.4 * edge, self_=0.008, cling=1.6)
    td = D.beneath(t, td, s, sd, gap=0.010); jd = D.beneath(j, jd, t, td); jp = D.finish(j, D.beneath(j, jd, s, sd), 6300, W.leg_panels, lines=W.trouser(m, waist, hem)[:2])
    im, nm = W.denim(b, jp, denim, waist, hem, fade=0.16, light=light, stitch=stitch, seed=seed)
    stage.add("jeans", jp, 0.85, rough=0.88, image=im, normal=nm)
    shown = lambda p, arm: (arm < 0.3) & (p[:, 2] > m.neck[2] - 0.02) & (np.abs(p[:, 0]) < C.opening(m, p) + 0.045) | (C.neck_line(m, p, **line) < 0.05) | (p[:, 1] < shirt_hem + 0.05)
    tp = D.finish(t, td, 3500, W.top_panels, keep=shown, lines=[W.neckline(m, **line)], over=(s, sd))
    im, nm = W.tee(b, tp, tee, lambda p: C.neck_line(m, p, **line), draw=lambda S: F.torso(S, seed + 1, m.waist, m.shoulder[1] - 0.13, m.k, deep=0.0034, wide=0.014, drape=5))
    stage.add("tee", tp, 0.9, rough=0.95, image=im, normal=nm)
    stage.add("teeband", W.ribbed(W.neckband(D, tp, line, wide=0.017, proud=0.003), tee), 0.7, rough=0.95)
    turned = W.smooth(shirt_hem + 0.070, shirt_hem + 0.030, s.rest[:, 1]) * (s.arm < 0.5)       # sewn double, like the fronts
    sp = D.finish(s, sd, 8000, W.top_panels, even=6, stiff=np.maximum(edge, turned), thick=0.004, lines=W.shirt_edges(m, shirt_hem, cuff, lambda p: np.abs(p[:, 0]) - C.opening(m, p)))
    im, nm = W.shirt_cloth(b, sp, shirt, shirt_hem, cuff, draw=lambda S: (F.sleeves(S, seed + 5, deep=0.0058, wide=0.013, cuff=cuff, rings=3), F.shirt(S, seed + 7, m, m.k)))
    stage.add("shirt", sp, 0.85, rough=0.92, image=im, normal=nm)
    im, nm = W.swatch(shirt); turned = [0.5, 0.7, 0.85, 1, 1, 0.9, 0.6]
    stage.add("collar", W.merge([W.edged(W.collar(D, sp), 60, [0.5, 0.6, 0.65, 0.85, 1.05, 1.0, 0.95, 0.55, 0.5, 0.45]), *(W.edged(W.rolled(D, sp, k), 26, turned) for k in "LR")]), 0.8, rough=0.92, image=im, normal=nm, normal_scale=0.5)
    stage.add("buttons", W.buttons(D, sp, button), 0.6, rough=0.5)
    stage.add("shoes", W.merge([pair, shaft(b, hem, 0.002, "e4e0da" if shoe == "sneaker" else "8a8a8a")]), 0.8, **leather)
    if watch:
        stage.add("watch", W.watch(b), 0.5, rough=0.4)
    c = b.v[b.quads].mean(1); arm = m.arm(b.W)[b.quads].mean(1) > 0.5
    hidden = np.where(arm, m.sleeve(c) < cuff - 0.10, C.neck_line(m, b.v, **line)[b.quads].min(1) > 0.002) | (b.region == "feet")
    return hidden, sole, W.sink(m, C.neck_line(m, b.v, **line), cuff - 0.02)


def wear(b, stage, dresser):
    """Charcoal tee under an open olive overshirt, dark jeans, white sneakers, a leather-strap watch."""
    return outfit(b, stage, dresser, "4c4a3b", "3a3a42", "25262d", "4a4e5a", "3c3c44", "sneaker", ("d2cdc6", "c9c4bd", "dad6cf"), watch=True, scoop=0.036)
