# The deck's lamps (run by 15-deck-scene.py), as the 360s and the lighting of the plan's rooms have them; 16-evening.py tunes them by kind.
GOLD, SOFT, POOLC = (1, .66, .34), (1, .77, .66), (.72, 1, .86)
def down(x, y, p=1): x, y = M(x, y); spot(x, y, CUT - .05, 74 * p, 74, L_, GOLD, 1, .06); spot(x, y, CUT - .04, 15 * p, 158, L_, SOFT, 1, .3)
for x, y in [(x, y) for x in (985, 1090, 1195) for y in (560, 640, 710)] + [(960, 790), (960, 900), (1390, 560), (1475, 560), (1560, 560), (1390, 690), (1475, 690), (1560, 690), (1390, 780), (1560, 780)]: down(x, y)          # yoga, pilates
for x in range(960, 2380, 128): down(x, 1054)
for y in (700, 770, 850, 930, 1180, 1270, 1370, 1480): down(1718, y)
for x, y in [(x, y) for x in (985, 1090, 1195) for y in (1190, 1300, 1410, 1530)] + [(1330, 1440), (1430, 1440), (1540, 1440)]: down(x, y)          # gym
for x, y in [(x, y) for x in (2250, 2350, 2455) for y in (1190, 1290, 1390, 1490, 1590)]: down(x, y)          # juice bar
for x, y in ((1845, 560), (1902, 560), (1958, 560), (2025, 560), (1855, 720), (1960, 720), (2065, 700), (2180, 545), (2260, 545), (2340, 545), (2210, 640), (2210, 730), (2350, 650), (2440, 640), (2440, 760), (2350, 780), (2150, 860), (2250, 920), (2330, 920), (2440, 850), (2500, 700), (2500, 850)): down(x, y, .8)          # changing rooms
for x, y in ((1490, 900), (1375, 1180), (1445, 1180), (1560, 1180), (1860, 870), (2040, 870), (1860, 1180), (2040, 1180), (1960, 1400), (1960, 1610), (1470, 1620), (1130, 830), (1720, 1490)): spot(*M(x, y), CUT - .05, 16, 150, L_, SOFT, 1, .3)          # rooms behind
OLD = lambda x, y: ((x - 1066) / 35.2, (648 - y) / 35.2)
for x, y in [(x, 152) for x in range(520, 1660, 110)] + [(x, 1136) for x in range(500, 1800, 110)] + [(430, y) for y in range(230, 1060, 105)]: spot(*OLD(x, y), 2.9, 62, 86, L_, GOLD, 1, .1)          # garden walks
for x, y in [(x, y) for x in (1730, 1835) for y in range(320, 980, 105)] + [(1945, y) for y in range(400, 920, 95)] + [(x, 106) for x in range(1720, 2260, 110)] + [(2020, 1090), (1950, 1090), (2060, 52), (1900, 1090), (2000, 1186), (2120, 1186), (2300, 1102)]: spot(*OLD(x, y), 3.0, 60, 92, L_, GOLD, 1, .12)          # terrace, pavilion, cabana, ramp
for y in range(110, 1130, 92): spot(*OLD(2490, y), 1.6, 76, 92, L_, GOLD, 1, .1)          # sun deck
for x, y in ((530, 540), (600, 700), (590, 860), (600, 1030), (590, 1200), (545, 1380), (560, 1500), (670, 1570), (690, 1340)): spot(*M(x, y), 3.0, 92, 96, L_, GOLD, 1, .12)          # front garden
for x0, x1, y, to in ((900, 2960, 243, 214), (3290, 3680, 243, 214), (900, 3330, 1858, 1882)):          # grazing up the green walls
    n = round((x1 - x0) / 118)
    for i in range(n + 1): x = x0 + (x1 - x0) * i / n; spot(*M(x, y), .45, 62, 100, L_, GOLD, 1, .1, aim=(*M(x, to), 2.3))
for x, y in ((2895, 900), (2895, 1200), (2640, 940), (2650, 1165), (2590, 560), (2660, 490)): point(*M(x, y), 1.3, 24, L_, GOLD, .15)
for nm, p, zc, leaf in K.TREES: x, y = np.mean(p, 0); point(*M(x, y), 1.0, 26, L_, GOLD, .12); a = M(x + 8, y + 8); spot(*a, .6, 60, 70, L_, GOLD, .8, .05, aim=(*M(x, y), 4)); r_ = math.sqrt(area([MP(q) for q in p]) / math.pi); spot(*M(x, y), zc + 5, 23 * r_, 70, L_, GOLD, 1, .3)
def under(x, y, dx, dy, p=1): c = M(x, y); spot(c[0], c[1], .50, 210 * p, 84, L_, POOLC, 1, .05, aim=(c[0] + dx * 2.3, c[1] + dy * 2.3, -.05))          # lights in the pool's walls, fanning over the tiles
for y in range(385, 1630, 47): under(3602, y, -1, 0, .66)
for y in (1012, 1054, 1096, 700, 1425): under(3078, y, 1, 0, .45)
for x in (3010, 3065, 3120): under(x, 355, 0, -1, .5); under(x, 1604, 0, 1, .5)
for x in range(3262, 3590, 47): under(x, 355, 0, -1, .55); under(x, 1638, 0, 1, .55)
for k, p in K.FLOORS:
    if k == 'platform' and p[0][0] > 3200 and p[0][1] < 1500: tube('raftled', [(*MP(q), .0) for q in K.offset(p, 2)], .012, led, A, True, False)
for q in K.LANTERNS: x, y = np.mean(q, 0); z = LOW if x > 3500 else 0; point(*M(x, y), z + .62, 14, L_, GOLD, .1)
