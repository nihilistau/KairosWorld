"""Shannon: late twenties, 1.68 m, messy black hair with a blue-violet sheen."""

HEIGHT = 1.68
HEAD = 0.226          # chin to crown
BODY = dict(gender="female", muscle=0.52, weight=0.44, height=0.5, proportions=0.75, race=(0.8, 0.2, 0.0), cup=0.42, firm=0.7)

SKIN = dict(skin="d9b8ae", light="eed9d2", warm="c07270", deep="7b4c47", lip="b67377", lid="c07a6c", lid_amount=0.28, lid_light=1.0, blush=0.75, contour=0.55, far=0.35, cheek_light=0.8, hollow=0.45,
            brow="1f1618", iris="201814", iris_in="332823", eye_shade=0.65, eye_far=0.5, iris_size=0.42, iris_at=(0.0, 0.05), glint=(0.03, 0.12), liner=1.0, liner_low=0.55, lash_length=0.95)


HAIRLINE = [(0, 66), (18, 64), (35, 52), (52, 30), (66, 8), (78, -14), (88, -8), (100, 6), (118, -22), (150, -62), (180, -72)]
HAIR = dict(scalp="0c0c13", rough=0.78, feather=0.010)
SIDES = {"R": [(0.12, 0.082), (0.09, 0.106), (0.06, 0.121), (0.0, 0.133), (-0.05, 0.140), (-0.09, 0.128), (-0.14, 0.120), (-0.22, 0.125)],
         "L": [(0.12, 0.080), (0.09, 0.096), (0.056, 0.108), (0.017, 0.116), (-0.023, 0.120), (-0.067, 0.128), (-0.10, 0.138), (-0.22, 0.140)], "ends": [(-0.20, -0.255), (-0.185, -0.24)]}
LOCKS = [   # over the portrait: points (its pixels), height above the skin along the lock, how many strips, how far they spread, strip width
    # her right: outline first, then inward
    ([(1500, 152), (1440, 128), (1385, 140), (1330, 172), (1295, 215), (1262, 258), (1243, 285), (1253, 316), (1244, 346), (1208, 372), (1191, 405), (1196, 442), (1215, 480), (1226, 508), (1208, 527), (1183, 516)], (.014, .024, .028, .030, .030), 4, .0065, .0095),
    ([(1500, 158), (1432, 140), (1368, 164), (1315, 210), (1284, 255), (1266, 298), (1262, 332), (1236, 362), (1206, 388), (1200, 420), (1214, 456), (1233, 486), (1230, 520), (1250, 546), (1284, 556)], (.014, .024, .030, .030, .030), 4, .0070, .0100),
    ([(1498, 164), (1420, 152), (1352, 186), (1306, 236), (1288, 286), (1282, 328), (1260, 362), (1240, 396), (1250, 430), (1274, 450), (1270, 480), (1246, 505), (1240, 535), (1262, 562)], (.014, .024, .030, .028, .028), 4, .0070, .0100),
    ([(1494, 168), (1412, 160), (1350, 198), (1317, 245), (1304, 292), (1298, 332), (1280, 366), (1262, 398), (1240, 428), (1226, 452), (1236, 478), (1262, 494), (1272, 520), (1258, 548)], (.014, .024, .028, .024, .024), 5, .0085, .0105),
    ([(1490, 172), (1404, 168), (1348, 212), (1322, 258), (1310, 300), (1303, 342), (1290, 384), (1282, 424), (1290, 462), (1300, 500), (1290, 535), (1296, 575)], (.012, .022, .022, .014, .018, .024), 5, .0080, .0105),
    # the locks that cross her right eye, and the single hairs beside them
    ([(1494, 172), (1446, 166), (1410, 190), (1388, 228), (1380, 268), (1374, 304), (1360, 340), (1334, 370), (1300, 386), (1266, 396)], (.010, .018, .015, .012, .010, .009), 3, .0045, .0070),
    ([(1490, 170), (1430, 162), (1392, 192), (1374, 232), (1368, 272), (1364, 306), (1352, 336), (1326, 360), (1296, 378), (1262, 400)], (.012, .020, .016, .012, .010, .009), 3, .0040, .0065),
    ([(1496, 180), (1470, 188), (1430, 198), (1408, 222), (1401, 256), (1405, 288), (1398, 314), (1380, 329)], (.008, .010, .007, .006, .005), 1, .001, .0018),
    ([(1480, 172), (1420, 186), (1380, 208), (1360, 244), (1357, 276), (1362, 304), (1350, 334), (1318, 366)], (.010, .014, .010, .007, .006), 1, .002, .0030),
    ([(1470, 170), (1410, 180), (1366, 212), (1338, 250), (1324, 290), (1318, 330), (1304, 362), (1284, 386)], (.012, .018, .012, .009, .008), 1, .002, .0040),
    # her left
    ([(1508, 170), (1545, 172), (1575, 194), (1600, 225), (1622, 264), (1646, 302), (1651, 332), (1642, 362), (1652, 395), (1674, 426), (1672, 456), (1652, 482), (1643, 506), (1662, 536), (1684, 556)], (.012, .020, .024, .026, .028), 4, .0060, .0095),
    ([(1505, 176), (1550, 188), (1585, 224), (1610, 268), (1630, 308), (1629, 348), (1640, 384), (1660, 418), (1656, 454), (1640, 480), (1633, 510), (1648, 542), (1672, 560)], (.012, .020, .024, .026, .028), 4, .0070, .0100),
    ([(1500, 182), (1542, 204), (1576, 244), (1598, 290), (1612, 332), (1618, 370), (1634, 410), (1636, 446), (1618, 480), (1606, 514), (1614, 548), (1640, 575)], (.012, .018, .020, .020, .024), 5, .0080, .0105),
    ([(1496, 188), (1532, 222), (1558, 268), (1577, 312), (1592, 344), (1612, 384), (1613, 428), (1598, 460), (1576, 490), (1563, 525), (1572, 560), (1590, 590)], (.010, .014, .014, .014, .020, .026), 5, .0080, .0105),
    ([(1490, 194), (1522, 234), (1543, 280), (1556, 324), (1566, 362), (1582, 396), (1597, 424), (1598, 450), (1580, 476), (1556, 505), (1546, 545), (1556, 585)], (.008, .010, .009, .008, .016, .026), 4, .0050, .0085),
    ([(1478, 200), (1500, 232), (1524, 264), (1540, 304), (1550, 348), (1553, 384), (1545, 414)], (.004, .005, .005, .004), 2, .0030, .0040),
    ([(1482, 202), (1494, 232), (1512, 252), (1530, 280), (1540, 312), (1546, 344)], (.003, .003, .003, .003), 1, .0020, .0025)]


def hair(head):
    """Side part on her left; the long side falls past her right eye. Black, blue-violet where it catches light."""
    import numpy as np
    from . import hair as H, tresses as T
    tones = (H.linear("0a0d15"), H.linear("1b2234"), H.linear("37456a"), H.linear("667aa6"), 0.55)
    K = T.long_hair(head, HAIRLINE, 0.026, SIDES, tones, seed=3, gap=0.029, back_end=(-0.20, -0.265), wave=(0.011, 0.064), below=(0.045, -0.04), count=4, spread=0.009, width=0.0125, step=0.0095, strays=32, inner=0.72, front_left=(116, 72), front_right=(70, 60), dim=(0.45, 0.7))
    T.drawn(K, LOCKS, (H.linear("0d111b"), H.linear("28324b"), H.linear("4d5e88"), H.linear("7f93bd"), 0.7), np.random.default_rng(11), step=0.0078, hollow=0.6)
    return K.part()


FACE_TWEAK = {"*eyeBlink": -0.08}
MANNER = dict(stand="hip", weight=-1, talk="hip", lean="bench", sit="cross", lounge="curled", tilt=3, eyes=2, nod=-3, belly=0.14, loose=0.008)


def wear(b, stage, dresser):
    """Charcoal long-sleeve knit, dark slim jeans, black ankle boots, fine silver chains."""
    import numpy as np
    from .hair import linear
    from . import clothes as C, folds as F, wardrobe as W
    from .shoes import shaft, shoes
    m = C.Measures(b)
    boots, sole, leather = shoes(b, "boot", "1b1a1e", "0e0d0f")
    D = dresser(sole)
    waist, hem, knit_hem = m.hip + 0.105, 0.100, m.hip + 0.005
    j = C.jeans(b, knit_hem + 0.08, hem, ease=(0.004, 0.0055, 0.007), smooth=10).fine(0.0085, C.leg_cut(0.045)); y = j.rest[:, 1]
    jd = D.drape(j, "jeans", 0.05 * W.smooth(knit_hem + 0.03, knit_hem + 0.06, y) + 0.015 * W.smooth(hem + 0.05, hem + 0.01, y), thick=0.0035 + 0.009 * W.smooth(0.16, 0.11, y), bend=0.06, cling=1.5)
    line = dict(drop=0.006, scoop=0.022)
    t = C.top(b, knit_hem, 1.97, ease=0.009, sleeve_ease=(0.009, 0.010, 0.010, 0.006), smooth=26, fall=0.22, taper=0.10, **line)
    t.fine(0.0085, C.cloth_cut(sleeve=0.15, body=0.09, girth=0.05, cuff=0.10, hem=0.10, at=knit_hem))
    near = C.neck_line(m, t.rest, **line); torso = t.arm < 0.5; sl = m.sleeve(t.rest)
    hold = 0.3 * np.clip(1 - near / 0.02, 0, 1) * torso + 0.10 * W.smooth(1.84, 1.93, sl) * ~torso
    td = D.drape(t, "knit", hold, thick=0.0055 + C.lap(t, j, 0.004), bend=0.03, self_=0.007, cling=2.0)
    jp = D.finish(j, D.beneath(j, D.tuck(j, jd, above=knit_hem + 0.045), t, td), 6500, W.leg_panels, lines=W.trouser(m, knit_hem + 0.08, hem)[:2])
    im, nm = W.denim(b, jp, "343743", waist, hem, fade=0.16, light="5b6070", stitch="50505a")
    stage.add("jeans", jp, 0.85, rough=0.85, image=im, normal=nm)
    tp = D.finish(t, td, 8500, W.top_panels, stiff=W.rounded(b, t.rest, t.arm), lines=[W.neckline(m, **line), W.bottom(m, knit_hem), *W.cuffs(m, 1.97)])

    def folds(S):
        F.sleeves(S, 4, deep=0.0040, wide=0.012, cuff=1.78); F.torso(S, 6, m.waist, m.shoulder[1] - 0.105, m.k, deep=0.0038, wide=0.015); F.gathers(S, 8, knit_hem + 0.046, knit_hem + 0.10, 0.15, deep=0.0024)
    im, nm = W.knit(b, tp, "50515d", size=(2048, 2048), ribs=4, m=m, hem=knit_hem, neck=lambda p: C.neck_line(m, p, **line), tint="5f5c78", draw=folds)
    stage.add("knit", tp, 0.85, rough=0.95, image=im, normal=nm)
    stage.add("neckband", W.ribbed(W.neckband(D, tp, line), "50515d"), 0.7, rough=0.95)
    stage.add("boots", W.merge([boots, shaft(b, hem, 0.002, "8a8a8a")]), 0.8, **leather)
    chains = [W.chain(b, 0.004, 0.008), W.chain(b, 0.010, 0.022)]
    for c in chains:
        c["color"] = np.tile(linear("c9ccd6"), (len(c["v"]), 1))
    stage.add("chains", W.merge(chains), 0.3, rough=0.25, metal=1.0)
    # skin still showing: head, neck, hands
    c = b.v[b.quads].mean(1); arm = m.arm(b.W)[b.quads].mean(1) > 0.5
    hidden = np.where(arm, m.sleeve(c) < 1.90, C.neck_line(m, b.v, **line)[b.quads].min(1) > 0.002) | (b.region == "feet")
    return hidden, sole, W.sink(m, C.neck_line(m, b.v, **line), 1.99)
