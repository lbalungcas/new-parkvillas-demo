"""Level 1 (3rd floor), Lounge & Dining: arrival, lounge, bar, dining table, show kitchen and the terrace behind the bronze ring, after the shot list's plan;
the furniture stands where the 360s show it.   blender -b --factory-startup -P 18-lounge-scene.py"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from podium import *
import mathutils
m = start(); M1 = lambda x, y: K.M(1, x, y); BX = lambda x0, y0, x1, y1: (M1(x0, y1), M1(x1, y0))
oak = laid('l-oak', 'floor_oak_light.jpg', 2.4, 90, .42, .12, (.285, .252, .225), .75); boards = laid('l-deck', 'floor_deck.jpg', 2.3, 90, .55, .16, (.40, .43, .47)); tile = laid('l-tile', 'floor_stone_grey.jpg', 2.4, 0, .35, .05, (.8, .78, .74))
olive = fabric('l-olive', '#5b583c', 90, .35); lime = fabric('l-lime', '#7a7555', 90, .35); cush = fabric('l-cush', '#726e4e', 40, .8); grey = fabric('l-grey', '#a7a39c', 120, .5); cream = fabric('l-cream', '#cfc9bd', 120, .5)
verde = laid('l-verde', 'marble_patagonia.jpg', .8, 25, .16, 0, (.34, .37, .27), .7, spec=.5); rockm = laid('l-rock', 'marble_patagonia.jpg', 1.3, 40, .2, 0, (.42, .42, .45), .35, spec=.5); nero = laid('l-nero', 'marble_nero.jpg', 1.6, 15, .14, 0, (1.75, 1.45, 1.25), spec=.5); creamstone = laid('l-stone', 'marble_taj.jpg', 1.2, 0, .3, 0, (.95, .95, .93)); white = laid('l-white', 'marble_calacatta.jpg', .9, 0, .2, 0)
tablew = laid('l-table', 'wood_oak.jpg', 1.7, 80, .35, .06, (.385, .36, .35), .5); gun = principled('l-gun', '#6b6259', .38, .7); blue = principled('l-blue', '#474f59', .5); green = fabric('l-green', '#3a443b', 60, .5); pad = fabric('l-pad', '#6d6a45', 80, .5); pend = principled('l-pend', '#4d3d2f', .4, .75); fin = fabric('l-fin', '#77777a', 30, .3); leafg = m.moss
rugL = picture('l-rug', W + 'rug-lounge.jpg', -24.38, -.85, 5.35, 7.85, .97, bump=.5); rugD = picture('l-rugd', W + 'rug-dining.jpg', -24.25, 6.48, 4.52, 4.70, .97, bump=.5); sea = uv_image('l-sea', TEX + 'stone_wavepanel.jpg', .6, 2.4, gain=1.3, tint=(1, .93, .86))
# --- floors and walls
inner = K.GLASS + [(-18.0, -12.7), (-17.93, -4.5), (-9.3, -4.5), (-8.6, -1.0), (-8.6, .5), (-17.93, .5), (-17.93, 5.5), (-19.2, 5.5), (-19.2, 13.2)][::1]; flat('floor', [K.GLASS + [(-18.2, -4.45), (-8.4, -4.45), (-8.4, .45), (-17.9, .45), (-17.9, 5.55), (-18.2, 5.55)]], 0, oak, FL, .02); flat('service-floor', [[(-25.6, 10.72), (-19.2, 10.72), (-19.2, 13.4), (-22.3, 13.4), (-23.6, 13.1), (-24.8, 12.45), (-25.5, 11.4)]], .012, tile, FL)
outside(boards); front(skip=(9, 19)); shell('lounge', m.panel, oak, m.panel); columns(m.plaster, .385); glassleaf(*K.GLASS[9], 180, 1.33); glassleaf(*K.GLASS[19], 165.7, 1.2)
# --- the portal between arrival and lounge: a dark clad block, dark frames round both openings, light wood inside
(a, b), (c, d) = BX(564, 967.5, 625.5, 1006); extrude('column', [(a, b), (c, b), (c, d), (a, d)], [], 0, CUT, m.smoked, m.cap, SH)
for y in (904 + 9, 1100 - 3): (a, b), (c, d) = BX(558, y - 3, 628, y + 3); extrude('column', [(a, b), (c, b), (c, d), (a, d)], [], 0, CUT, m.smoked, m.smoked, SH)
for x, y, an in ((566, 965, 92), (623, 914, 268), (566, 1008, 268), (623, 1097, 92)): leaf(*M1(x, y), an, 1.0, m.smoked)
# between lounge and dining: two rounded boxes in light wood, four dark panels turned open
for x0, x1 in ((-24.6, -23.3), (-19.33, -18.05)): extrude('column', rrect(x0, .30, x1, 1.15, .22), [], 0, CUT, m.panel, m.cap, SH)
for x, an in ((-22.85, 96), (-21.77, 94), (-20.7, 92), (-19.7, 90)): c, s = rot(an); box('column', x, .72, .95, .07, 0, CUT, an, m.smoked, SH, px=False); flat('column-top', [[(x + c * u - s * v, .72 + s * u + c * v) for u, v in ((-.475, -.035), (.475, -.035), (.475, .035), (-.475, .035))]], CUT + .0005, m.smoked, SH)
# --- lounge
flat('rug', [rounded([(-21.41, -.89), (-20.65, -.89), (-19.9, -1.16), (-19.35, -1.76), (-19.13, -2.52), (-19.08, -3.3), (-19.1, -4.6), (-19.3, -6.0), (-19.6, -7.2), (-19.67, -7.73), (-20, -8.39), (-20.65, -8.66), (-21.85, -8.6), (-22.83, -8.28), (-23.59, -7.73), (-24.13, -7.08), (-24.33, -6.32), (-24.24, -5.67), (-23.91, -4.58), (-23.6, -3.3), (-23.37, -2.3), (-22.83, -1.54), (-22.07, -1.05)], 2, True)], .022, rugL, FL, .02)
soft('sofa', [(-22.45, -1.15), (-22.95, -1.55), (-23.4, -2.2), (-23.75, -2.95), (-24.1, -3.8), (-24.3, -4.4), (-24.15, -4.75), (-23.8, -4.8), (-23.45, -4.5), (-23.1, -3.75), (-22.65, -2.95), (-22.2, -2.25), (-21.85, -1.7), (-22.0, -1.35)], .05, .43, .10, olive, FU, px=False)
soft('sofa-back', [(-22.55, -1.25), (-23.0, -1.6), (-23.42, -2.25), (-23.77, -3.0), (-24.1, -3.8), (-24.28, -4.35), (-24.12, -4.42), (-23.98, -4.3), (-23.75, -3.75), (-23.42, -3.0), (-23.08, -2.35), (-22.72, -1.85), (-22.42, -1.5)], .30, .74, .10, olive, FU, px=False)
soft('sofa', [(-19.98, -3.48), (-19.0, -3.62), (-18.88, -4.2), (-19.1, -5.0), (-19.25, -5.8), (-19.35, -6.7), (-19.55, -7.6), (-19.8, -8.35), (-20.25, -8.7), (-20.8, -8.8), (-21.9, -8.8), (-22.08, -8.6), (-21.98, -7.92), (-21.6, -7.75), (-21.1, -7.35), (-20.8, -6.7), (-20.55, -5.9), (-20.3, -5.1), (-20.1, -4.4)], .05, .43, .10, olive, FU, px=False)
soft('sofa-back', [(-19.75, -3.5), (-18.98, -3.62), (-18.86, -4.2), (-19.08, -5.0), (-19.23, -5.8), (-19.33, -6.7), (-19.53, -7.6), (-19.78, -8.33), (-20.24, -8.69), (-20.8, -8.79), (-21.3, -8.80), (-21.3, -8.5), (-20.8, -8.46), (-20.4, -8.36), (-20.08, -8.08), (-19.88, -7.5), (-19.68, -6.65), (-19.58, -5.75), (-19.43, -4.95), (-19.25, -4.2), (-19.38, -3.85)], .30, .74, .10, olive, FU, px=False)
seam = principled('l-seam', '#3b3920', .95)
for a, b in (((-22.95, -1.62), (-22.35, -2.3)), ((-23.6, -2.75), (-22.92, -3.2)), ((-24.05, -3.85), (-23.42, -4.1)), ((-19.0, -4.85), (-20.18, -4.7)), ((-19.2, -5.75), (-20.48, -5.8)), ((-19.35, -6.7), (-20.75, -6.9)), ((-19.75, -8.2), (-21.1, -7.4)), ((-20.9, -8.7), (-21.35, -7.62))):
    p, q = ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), b); tube('seam', [(*p, .435), (*q, .432)], .008, seam, FU, smooth=False)
for x, y, w, d, a, t in ((-23.25, -2.65, .50, .40, 60, 24), (-23.62, -3.55, .48, .38, 66, 24), (-19.52, -4.35, .50, .40, -78, 24), (-19.68, -5.15, .46, .38, -80, 24), (-19.86, -6.55, .5, .4, -82, 24), (-20.25, -7.75, .52, .42, -120, 24), (-20.75, -8.2, .48, .38, 200, 22)): pillow('cush', x, y, w, d, .17, a, .60, cush, FU, px=False, tilt=t)
for p, q in (((-21.25, -2.5), (-20.85, -2.85)), ((-21.98, -2.9), (-22.25, -3.35)), ((-21.4, -6.16), (-21.46, -6.65)), ((-22.47, -6.32), (-22.3, -6.76))): L = [(*p, .33), (*q, .36)]; pebble('coffee', L, .36, .40, .012, verde); pebble('coffee-leg', L, .02, .36, .02, gun, .93)
moss(-21.3, -2.55, .40, .17); moss(-22.4, -6.4, .40, .15); [vase(x, y, .40, .028, .09, m.glass) for x, y in ((-22.12, -3.2), (-22.02, -3.05), (-22.2, -3.3))]; book(-21.44, -6.3, .40, 20)
def lounger(x, y, ang):
    """the armchair on its star foot: a wide shell open to the front"""
    p = at(x, y, ang); soft('arm-shell', [p(u, v) for u, v in ((.42, .46), (.10, .53), (-.28, .47), (-.46, .30), (-.50, 0), (-.46, -.30), (-.28, -.47), (.10, -.53), (.42, -.46), (.40, -.36), (.06, -.40), (-.20, -.35), (-.31, -.22), (-.34, 0), (-.31, .22), (-.20, .35), (.06, .40), (.40, .36))], .28, .74, .06, lime, FU, px=False); soft('arm-seat', [p(u, v) for u, v in ((.46, .36), (0, .40), (-.30, .28), (-.36, 0), (-.30, -.28), (0, -.40), (.46, -.36), (.50, 0))], .24, .47, .08, lime, FU, px=False); pillow('cush', *p(-.24, 0), .42, .30, .16, ang + 90, .62, cush, FU, px=False, tilt=-24)
    for k in range(4): q = at(x, y, ang + 45 + 90 * k); tube('foot', [(*q(0, 0), .05), (*q(.34, 0), .03)], .018, m.black, FU, smooth=False)
lounger(-19.95, -2.35, 205); lounger(-23.45, -5.78, 5); lounger(-23.28, -7.2, 42)
for x, y in ((-20.2, -1.81), (-23.72, -6.59)): round_table(x, y, .30, .5, m.ebony, m.ebony, .16)
for x, y in ((-20.5, -3.75), (-20.65, -4.35)): round_table(x, y, .25, .46, m.white, gun, .20)
vase(-20.2, -1.8, .5, .045, .24, m.glass); vase(-20.45, -3.72, .46, .05, .12); vase(-20.56, -3.82, .46, .035, .16); moss(-20.65, -4.35, .46, .14); book(-23.75, -6.6, .5, 12)
extrude('lampfoot', polar(-18.75, -5.07, .22, 28), [], 0, .06, m.black, nero, FU); tube('arc', [(-18.75, -5.07, .06), (-18.75, -5.07, 1.5), (-18.95, -5.07, 2.1), (-19.5, -5.05, 2.38), (-20.1, -5.02, 2.28), (-20.35, -5.0, 2.08)], .016, m.black, FU); extrude('dome', polar(-20.35, -5.0, .27, 32), [], 1.93, 2.06, pend, pend, FU); spot(-20.35, -5.0, 1.9, 30, 110, LA, GOLD, 1, .1)
box('art', -18.0, -6.75, .04, 1.65, .95, 1.95, 0, sea, FU, px=False); box('art', -19.27, 7.72, .04, 1.35, .75, 2.45, 0, principled('l-gold', '#a98a3a', .4, .4), FU, px=False); box('art', -19.30, 7.72, .03, .92, .95, 2.2, 0, principled('l-violet', '#4b4257', .5), FU, px=False)
# --- bar
for T, S in (((-24.66, -8.75), ((-25.16, -7.96), (-25.03, -9.58), (-24.01, -9.58))), ((-22.69, -11.03), ((-22.38, -10.18), (-23.44, -10.62), (-22.97, -11.84), (-21.9, -11.46)))):
    round_table(*T, .40, .5, rockm, m.ebony, .2); book(T[0] + .05, T[1] - .04, .5, 25); vase(T[0] - .14, T[1] + .1, .5, .04, .14)
    for x, y in S: tub(x, y, math.degrees(math.atan2(T[1] - y, T[0] - x)), .42, grey, .72)
round_table(-25.47, -8.77, .17, .48, m.ebony, m.ebony, .1); round_table(-23.6, -11.34, .17, .48, m.ebony, m.ebony, .1)
top = [(-19.23, -9.46), (-19.06, -9.65), (-18.99, -10.09), (-19.56, -10.65), (-20.25, -11.28), (-20.43, -11.53), (-20.77, -11.5), (-20.84, -10.9), (-20.31, -10.02)]; extrude('counter', top, [], .93, 1.0, rockm, rockm, FU); stone('counter-foot', [(-19.95 + (x + 19.95) * .72, -10.55 + (y + 10.55) * .72) for x, y in rounded(top, 2, True)], 0, .93, rockm, FU, 3, .02, 4); tub(-19.35, -10.75, 140, .30, m.ebony, .62)
for x, y, h in ((-20.1, -10.6, .14), (-19.95, -10.45, .10), (-20.35, -10.95, .2)): vase(x, y, 1.0, .05, h, creamstone)
cab = [K.M(1, 200 + x / 2, 850 + y / 2) for x, y in ((690, 1025), (712, 1040), (705, 1070), (680, 1105), (650, 1125), (615, 1137), (600, 1120), (605, 1105), (640, 1090), (665, 1060), (675, 1035))]; extrude('cabinet', cab, [], 0, 2.62, m.black, m.black, FU); strip([(x - .05, y + .05) for x, y in cab[6:]], 1.0); strip([(x - .05, y + .05) for x, y in cab[6:]], 1.7); point(-19.3, -11.6, 1.6, 20, LA, GOLD, .15)
sheer([(-18.25, -11.95), (-18.35, -12.45), (-19.0, -12.52), (-20.6, -12.52)], mat=fin, wave=.05)
# --- dining
flat('rug', [rounded([(-23.17, 6.39), (-22.06, 6.44), (-20.94, 6.22), (-20.17, 5.83), (-19.78, 5.17), (-19.78, 4.5), (-20.06, 3.72), (-20.8, 2.6), (-22.06, 1.83), (-22.94, 2.06), (-23.61, 2.61), (-23.89, 3.28), (-24.2, 4.6), (-24.06, 5.83), (-23.72, 6.22)], 2, True)], .022, rugD, FL, .02)
c = (-22.06, 4.39); T = rounded([M1(x, y) for x, y in ((371, 716), (403, 714), (431, 724), (444, 746), (441, 770), (424, 789), (397, 793), (377, 780), (362, 758), (359, 735))], 2, True); soft('dtable', T, .71, .76, .02, tablew, FU, smooth=False, px=False); extrude('dtable-leg', [(c[0] + (x - c[0]) * .42, c[1] + (y - c[1]) * .42) for x, y in T], [], .02, .71, m.ebony, m.ebony, FU); moss(*c, .76, .30)
def dchair(x, y, ang):
    p = at(x, y, ang); soft('dseat', [p(u, v) for u, v in ((.24, .20), (-.05, .23), (-.20, .14), (-.20, -.14), (-.05, -.23), (.24, -.20))], .40, .48, .03, pad, FU, px=False); ringpart('dback', *p(.02, 0), .22, .29, ang + 82, ang + 278, .62, .74, .03, green)
    for u, v in ((.18, .22), (.18, -.22), (-.2, .2), (-.2, -.2)): box('dleg', *p(u, v), .06, .05, .02, .64, ang, m.walnut, FU, px=False)
for x, y in ((373.5, 695), (406.5, 692.5), (440, 706), (461, 739), (452.5, 773.5), (430, 805), (392.5, 809), (360, 792.5), (344, 759), (346.5, 725)): x, y = M1(x, y); dchair(x, y, math.degrees(math.atan2(c[1] - y, c[0] - x)))
extrude('pendant', polar(c[0] + .15, c[1] + .5, .30, 32), [], 1.86, 1.98, pend, pend, FU); point(c[0] + .15, c[1] + .5, 1.78, 30, LA, GOLD, .12)
# buffet in its niche: black and lit, beside it a light cabinet
box('buffet', -18.84, 4.46, .62, 2.2, 0, 2.55, 0, m.black, FU, px=False); [tube('led', [(-19.17, 3.42, z), (-19.17, 5.5, z)], .008, m.led, FU, smooth=False) for z in (.9, 1.35, 1.8, 2.25)]; leaf(-19.16, 3.38, 192, .62, m.black, 2.5); leaf(-19.16, 5.54, 168, .62, m.black, 2.5); box('buffet', -18.80, 2.27, .70, 2.0, 0, 2.6, 0, m.panel, FU, px=False); point(-19.35, 4.46, 1.6, 10, LA, GOLD, .15)
# --- show kitchen: the faceted island with two stools, the units along the wall
isl = [(-24.17, 9.15), (-22.06, 9.0), (-20.69, 9.34), (-20.35, 8.36), (-22.0, 7.92), (-24.35, 8.11)]; extrude('island', isl, [], .84, .92, nero, nero, FU); extrude('island-foot', [(-22.3 + (x + 22.3) * .62, 8.62 + (y - 8.62) * .62) for x, y in isl], [], 0, .84, nero, nero, FU); extrude('cooktop', [(-23.4, 8.36), (-22.5, 8.30), (-22.5, 8.78), (-23.4, 8.82)], [], .92, .925, m.black, m.black, FU); vase(-21.2, 8.75, .92, .06, .22, m.steel); vase(-21.05, 8.6, .92, .04, .14); pot(-21.4, 8.6, .07, .16, 'fern', .22, m.black, .92)
for x, y in ((-21.48, 7.45), (-20.85, 7.62)): soft('stool', polar(x, y, .21, 20), .60, .68, .03, pad, FU, px=False); ringpart('stoolback', x, y, .20, .25, 200, 340, .82, .96, .02, m.ebony); [tube('stoolleg', [(x + u * .15, y + v * .15, .6), (x + u * .23, y + v * .23, 0)], .012, m.black, FU, smooth=False) for u in (-1, 1) for v in (-1, 1)]
def units(x0, x1, y0, y1, h, mat, top): (a, b), (c_, d) = BX(x0, y0, x1, y1); box('units', (a + c_) / 2, (b + d) / 2, c_ - a, d - b, 0, h, 0, mat, FU, px=False); flat('unit-top', [[(a, b), (c_, b), (c_, d), (a, d)]], h + .002, top, FU)
units(257.5, 286, 506, 531, 2.5, blue, blue); units(286, 432, 506, 531, .92, blue, nero); units(432, 472.5, 506, 531, 2.5, blue, blue); (a, b), (c_, d) = BX(318, 511, 338, 527); box('sink', (a + c_) / 2, (b + d) / 2, c_ - a, d - b, .915, .93, 0, m.steel, FU, px=False); (a, b), (c_, d) = BX(370, 510, 400, 528); box('hob', (a + c_) / 2, (b + d) / 2, c_ - a, d - b, .92, .935, 0, m.black, FU, px=False); [strip([M1(x0, 509), M1(x1, 509)], z) for x0, x1 in ((288, 430),) for z in (1.35, 1.8)]
leaf(*M1(474, 504), -70, .92)          # the door to the service kitchen
units(392.5, 513.5, 393, 426, .9, m.steel, m.steel); units(320, 472.5, 472.5, 501, .9, m.steel, m.steel); [extrude('burner', polar(*M1(x, y), .11, 20), [], .9, .925, m.black, m.black, FU) for x in (402, 418) for y in (402, 416)]; (a, b), (c_, d) = BX(342, 478, 362, 495); box('sink', (a + c_) / 2, (b + d) / 2, c_ - a, d - b, .9, .91, 0, m.dark, FU, px=False)
# --- arrival, and the accessible toilet beside it
tub(-14.88, -3.62, 68, .44, cream, .74); tub(-13.42, -3.62, 112, .44, cream, .74); round_table(-14.15, -2.95, .38, .50, white, m.ebony, .28); vase(-14.15, -2.95, .5, .045, .13, creamstone); o = plant('fern', -14.15, -2.95, .6, .16, FU, rnd); extrude('side', polar(-13.12, -2.98, .19, 24), [], 0, .5, m.ebony, m.ebony, FU)
flat('tile', [[(-12.5, -4.4), (-9.33, -4.4), (-9.33, -1.1), (-12.5, -1.1)]], .012, tile, FL); soft('wc', [(-9.45, -4.05), (-9.45, -3.6), (-9.85, -3.6), (-10.05, -3.82), (-9.85, -4.05)], .05, .42, .05, m.white, FU, px=False); box('basin', -9.62, -2.35, .5, .9, .72, .88, 0, m.white, FU, px=False); leaf(*M1(822, 969), -96, .95)
# --- terrace
round_table(-27.8, -3.45, .61, .74, creamstone, creamstone, .28, .05)
def weave(x, y, ang, r=.33):
    x, y = terraced(x, y, .33); p = at(x, y, ang); soft('wseat', [p(u, v) for u, v in ((.26, .25), (-.22, .24), (-.22, -.24), (.26, -.25))], .40, .45, .02, m.black, FU, smooth=False, px=False); ringpart('wback', *p(0, 0), r - .04, r, ang + 95, ang + 265, .45, .82, .015, m.black)
    for v in (-.29, .29): box('warm', *p(.02, v), .46, .045, .60, .64, ang, m.black, FU, px=False)
    for u, v in ((.24, .27), (.24, -.27), (-.22, .27), (-.22, -.27)): box('wleg', *p(u, v), .035, .035, 0, .62, ang, m.black, FU, px=False)
for x, y in ((-28.6, -3.95), (-26.95, -3.38), (-28.1, -2.5)): weave(x, y, math.degrees(math.atan2(-3.45 - y, -27.8 - x)))
def wood(x, y, ang):
    x, y = terraced(x, y, .40); p = at(x, y, ang); soft('woodseat', [p(u, v) for u, v in ((.30, .27), (-.26, .27), (-.26, -.27), (.30, -.27))], .28, .40, .04, cream, FU, smooth=False, px=False); pillow('woodback', *p(-.24, 0), .52, .24, .34, ang + 90, .52, cream, FU, px=False)
    for v in (-.32, .32): box('woodarm', *p(.02, v), .66, .06, .52, .56, ang, m.walnut, FU, px=False)
    for u, v in ((.30, .32), (.30, -.32), (-.28, .32), (-.28, -.32)): box('woodleg', *p(u, v), .05, .05, 0, .54, ang, m.walnut, FU, px=False)
for x, y, a in ((-27.05, -8.45, 215), (-28.15, -9.75, 60), (-28.4, 5.75, 20), (-27.6, 4.3, 80), (-26.6, 11.2, 215), (-27.5, 9.9, 70), (-25.4, -13.1, 120), (-27.0, -11.6, 40)): wood(x, y, a)
for x, y, r in ((-28.05, -8.72, .26), (-26.8, 0, .24), (-27.3, 5.3, .30), (-26.95, 10.55, .26), (-26.3, -12.6, .3), (-26.95, 8.0, .24)): x, y = terraced(x, y, r); round_table(x, y, r, .52, m.white if r < .3 else creamstone, m.walnut, .10)
soft('daybed', polar(-28.35, 9.15, .72, 32), .06, .34, .06, principled('l-weave', '#7b6a55', .9), FU, px=False); soft('daybed', polar(-28.35, 9.15, .62, 32), .32, .46, .06, cream, FU, px=False); ringpart('dayback', -28.35, 9.15, .60, .74, 100, 260, .3, .82, .05, principled('l-weave', '#7b6a55', .9)); pillow('cush', -28.6, 9.3, .4, .3, .15, 95, .52, grey, FU, px=False, tilt=20)
for x, y, r, h, k, s in ((-28.25, -4.85, .30, .50, 'fern', .55), (-28.45, -5.6, .40, .62, 'bush', .62), (-28.25, -6.45, .28, .46, 'fern', .5), (-28.2, -.55, .30, .5, 'fern', .5), (-28.0, .35, .38, .6, 'bush', .55), (-28.15, 7.85, .3, .5, 'fern', .5), (-28.1, 7.1, .28, .46, 'phil', .5), (-28.75, 6.65, .44, .66, 'bush', .66),
    (-27.9, 1.9, .34, .55, 'bush', .6), (-27.85, 2.95, .26, .45, 'fern', .5), (-29.35, 11.6, .36, .56, 'bush', .6), (-28.1, 13.2, .36, .56, 'bush', .62), (-27.1, 13.65, .30, .5, 'phil', .55), (-25.7, 14.0, .36, .56, 'bush', .6), (-29.2, -8.0, .42, .64, 'bush', .7), (-29.1, -7.05, .28, .46, 'phil', .5), (-28.9, -11.0, .34, .56, 'bush', .6), (-28.2, -11.95, .28, .46, 'fern', .5), (-24.6, -13.7, .42, .66, 'bush', .72), (-23.2, -13.75, .32, .52, 'phil', .55), (-26.3, -13.55, .28, .46, 'fern', .5), (-27.3, -5.85, .24, .4, 'fern', .42)):
    x, y = terraced(x, y, r); pot(x, y, r, h, [] if k == 'bush' else k, s)
    if k == 'bush': shrub(x, y, s, h + .18)
    point(x + .3, y + .12, .12, 5, LA, GOLD, .06)
# --- lamps
lounge = [(-24.7, .15), (-18.1, .15), (-18.1, -12.5), (-22.5, -12.5), (-24.2, -11.9), (-25.6, -9.9), (-25.8, -7.5), (-25.3, -4.8), (-24.7, -1.5)]; dining = [(-24.8, 1.3), (-19.3, 1.3), (-19.3, 9.7), (-25.8, 9.7), (-25.9, 7.5), (-25.3, 4)]; print('lamps', lamps(lounge), lamps(dining), lamps([(-25.2, 10.6), (-19.3, 10.6), (-19.3, 13.2), (-22.3, 13.2), (-24, 12.6)], 1.6, .8), lamps([(-17.9, .35), (-8.5, .35), (-8.5, -1.0), (-12.75, -1.0), (-12.75, -4.4), (-17.9, -4.4)], 1.5), lamps([(-12.5, -4.4), (-9.4, -4.4), (-9.4, -1.1), (-12.5, -1.1)], 1.6, .6), lamps([(-8.4, -.93), (8.5, -.93), (8.5, 1.68), (-8.4, 1.68)], 1.8, .8))
wash([(-18.02, -12.2), (-18.02, -4.6)][::-1]); wash([(-19.25, 9.6), (-19.25, 5.9)]); wash([(-12.8, -4.38), (-17.6, -4.38)]); wash([(-16.3, .38), (-9, .38)]); wash([(-25.2, 9.7), (-20.6, 9.7)], 1.2)
for x, y in ((-27.6, -7.2), (-27.4, -10.2), (-25.2, -13.2), (-22.6, -13.3), (-27.3, -4.4), (-26.7, -1.6), (-26.6, 1.2), (-27.2, 3.8), (-27.8, 6.4), (-27.8, 9.0), (-27.2, 11.6), (-25.4, 13.3), (-22.8, 13.9)): spot(x, y, CUT - .05, 62, 54, LA, GOLD, .9); spot(x, y, CUT - .04, 10, 158, LA, SOFT, 1, .3)
roofs()
bpy.context.view_layer.update()
for c in (FL, SH, FU, 'planting', LA):          # what the floors above look down on, through the ring: a collection of its own (podium.py: lower)
    for o in list(coll(c).objects):
        b = [o.matrix_world @ mathutils.Vector(v) for v in o.bound_box] if o.type != 'LIGHT' else [o.location]; x, y = sum(v[0] for v in b) / len(b), sum(v[1] for v in b) / len(b)
        if o.name.startswith(('terrace', 'rail')) or not o.name.startswith(('floor', 'service', 'ring', 'fin', 'wall', 'column', 'led', 'curtain')) and x < -20 and not inside((x, y), K.GLASS + [(-18, -13), (-18, 13.4)]): coll('terrace').objects.link(o)
print('terrace', len(coll('terrace').objects)); save('lounge')
