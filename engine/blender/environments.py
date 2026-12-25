"""Twenty reusable miniature stages. Play area: x -2..2, y -1.3..0.9. Audience at -y."""
import math
from kit import *
import props as R
from props import WD, WL, WH, MT, BK, RD, TL, YL, BL, GN, PK, PU, CR, OR, GL, SCR
REG = {}
class Env:
    def __init__(s, eid): s.id = eid; s.m = Mesh('env_'+eid); s.anchors = {}; s.live = []; s.options = []; s.tint = {}; s.light = 'warm_indoor'; s.sky = '#CFE6F5'; s.dress = []
    def a(s, prim, c, loc=(0, 0, 0), rot=(0, 0, 0), **k): s.m.add(prim, mat(c[0], *c[1:]) if isinstance(c, tuple) else mat(c, .8), loc, rot, **k); return s
    def put(s, pid, x, y, z=0, rot=0, sc=1, top=None):
        q = R.Q(pid); R.REG[pid]['fn'](q); Rz = Matrix.Rotation(math.radians(rot), 3, 'Z'); A = np.array(Rz)*sc
        for mesh, pv in [(q.m, (0, 0, 0))]+[(p['mesh'], p['pivot']) for p in q.parts.values()]:
            if not mesh.V: continue
            o = sum(len(v) for v in s.m.V); s.m.V.append((mesh.verts()+np.array(pv))@A.T+np.array([x, y, z])); s.m.F += [tuple(i+o for i in f) for f in mesh.F]
            idx = []
            for mm in mesh.mats:
                if mm not in s.m.mats: s.m.mats.append(mm)
                idx.append(s.m.mats.index(mm))
            s.m.M += [idx[i] for i in mesh.M]; s.m.W += [{}]*len(mesh.verts())
        s.dress.append(pid)
        if top: s.anchors[top] = [x, y, z+float(np.concatenate([q.m.verts()])[:, 2].max())*sc]
        return s
    def alive(s, pid, x, y, z=0, rot=0, sc=1, part=None, speed=0): s.live.append(dict(asset=pid, at=[x, y, z], rot=rot, scale=sc, part=part, speed=speed)); return s
    def opt(s, *alts): s.options.append([dict(asset=a[0], at=[a[1], a[2], a[3] if len(a) > 3 else 0], rot=a[4] if len(a) > 4 else 0) if a else None for a in alts]); return s
    def floor(s, c, kind='plain', c2=None):
        s.a(box(9.4, 10.6, .3, .1, 3), c, (0, -2.7, -.3))
        if kind == 'planks': [s.a(box(9.2, .012, .004, .001, 1), c2, (0, -7.6+.42*i, 0)) for i in range(24)]
        if kind == 'tiles': [s.a(box(.88, .88, .012, .01, 1), c2, (-4.05+.9*i, -7.2+.9*j, -.004)) for i in range(10) for j in range(11) if (i+j) % 2]
        return s
    def wall(s, c, trim=WH, h=4.6, alts=(), dado=None, stripes=None):
        s.a(box(7.4, .2, h, .03), c, (0, 2.55, 0)); s.a(box(7.42, .06, .16, .02), trim, (0, 2.43, 0))
        if dado: s.a(box(7.4, .04, 1.05, .01), dado, (0, 2.44, 0)); s.a(box(7.42, .08, .06, .02), trim, (0, 2.43, 1.05))
        if stripes: [s.a(box(.22, .02, h-.1, .004, 1), stripes, (-3.3+.6*i, 2.445, .05)) for i in range(12)]
        for sg in (-1, 1): s.a(box(.2, 2.6, h, .03), c, (sg*3.6, 1.3, 0))
        if alts: s.tint[c.lstrip('#').lower()] = [a.lstrip('#').lower() for a in alts]
        return s
def EN(eid, name, light, sky, cat='indoor'):
    def d(fn): REG[eid] = dict(fn=fn, name=name, light=light, sky=sky, cat=cat); return fn
    return d

@EN('bedroom', 'Cozy bedroom', 'cozy_evening', '#C9D6F2')
def f(e): e.floor('#C89B6A', 'planks', '#A87B4C').wall('#8FA9D8', alts=('#D8A9B8', '#9CCBB4'), stripes='#9DB5DF').put('bed', -1.95, 1.35, rot=0).put('nightstand', -.95, 2.1, top='nightstand').put('table_lamp', -1.02, 2.15, .46).put('window', .75, 2.42, 1.35).put('curtains', .75, 2.3, 1.35).put('rug', .3, -.1).put('wardrobe', 2.4, 2.1).put('picture_frame', -1.9, 2.42, 1.9).put('teddy', 1.55, 2.0, 0, -20); e.opt(('plant', 1.6, 1.9), ('bookshelf', 1.55, 2.2), None); e.anchors['bed'] = [-1.95, .9, .45]
@EN('kitchen', 'Family kitchen', 'warm_indoor', '#FFE7C7')
def f(e):
    e.floor('#F4E6CF', 'tiles', '#E2B98B').wall('#F2C46D', alts=('#A9D6C5', '#F0A58F'), dado='#FFF4DF').put('counter', -1.1, 2.0, top='counter').put('oven', .15, 2.02, top='stove').put('fridge', 2.35, 1.95).put('counter', 1.2, 2.0).put('window', -1.1, 2.42, 1.45).put('pot', .3, 2.05, .63).put('kettle', 0, 1.95, .63).put('jar', 1.5, 2.0, .61).put('bowl', 1.15, 1.95, .61).put('bottle', .85, 2.1, .61)
    e.a(box(1.7, .32, .06, .015), WL, (1.05, 2.3, 1.75)); [e.put(p, .45+.32*i, 2.3, 1.81) for i, p in enumerate(('mug', 'jar', 'vase', 'teapot', 'mug'))]; e.put('wall_clock', .15, 2.42, 2.4).put('ceiling_lamp', 0, .9, 3.1); e.opt(('plant', -2.5, 1.9), ('bin', -2.4, 1.8), ('stool', -2.4, 1.6))
@EN('living_room', 'Living room', 'cozy_evening', '#F7D9C4')
def f(e): e.floor('#B98658', 'planks', '#9A6B40').wall('#6FB3A8', alts=('#D98F7A', '#8C9BD1'), dado='#F7EBD6').put('sofa', 0, 1.75, top='sofa').put('rug', 0, -.2).put('lamp', -1.5, 1.8).put('bookshelf', 2.3, 2.2).put('picture_frame', -.55, 2.42, 1.75).put('picture_frame', .25, 2.42, 1.95, sc=.8).put('plant', 1.4, 1.95, sc=1.3).put('wall_clock', -1.6, 2.42, 2.2); e.opt(('armchair', -2.4, .9, 0, 30), ('small_table', -2.3, 1.1), None); e.anchors['seat'] = [0, 1.45, .4]
@EN('office', 'Corporate office', 'office_lighting', '#DCE6F0')
def f(e): e.floor('#8FA3B8', 'tiles', '#9DB0C4').wall('#E6EBF2', alts=('#CFE3DA', '#F0E1CF'), dado='#B7C5D6').put('desk', -2.0, 1.7).put('computer', -2.05, 1.7, .56).put('office_chair', -2.0, 1.1, rot=180).put('filing_cabinet', 2.5, 2.05).put('filing_cabinet', 2.03, 2.05).put('whiteboard', .3, 2.2).put('water_cooler', 1.55, 2.05).put('plant', -.95, 2.05, sc=1.2).put('wall_clock', 1.9, 2.42, 2.2).put('paper_tower', 2.45, 2.0, 1.1, sc=.7).put('window', -2.1, 2.42, 1.35); e.opt(('printer', 2.1, 1.95, 1.1), ('trophy', 2.05, 1.95, 1.1), None)
@EN('supermarket', 'Supermarket', 'bright_daytime', '#E5F3E8')
def f(e):
    e.floor('#F2F2EC', 'tiles', '#D7E8DD').wall('#8CCB9B', alts=('#F2B66D', '#8FBBE8'))
    [e.put('market_shelf', x, 2.05) for x in (-2.5, 2.5)]; e.a(box(2.2, .12, .5, .04), RD, (0, 2.38, 3.0)); [e.a(extrude(star_pts(.14, .07), .03, .1), YL, (-.75+.5*i, 2.3, 3.25)) for i in range(4)]; e.put('basket', -1.5, 1.9); e.opt(('shopping_cart', 1.5, 1.7, 0, 60), ('crate', 1.45, 1.9), ('box_big', 1.45, 1.9)); e.anchors['door'] = [0, 2.25, 0]
@EN('restaurant', 'Restaurant', 'cozy_evening', '#F6D7B0')
def f(e): e.floor('#7A4B33', 'planks', '#5F3825').wall('#B5443C', alts=('#3F7C74', '#C98A45'), dado='#6B3A2A').put('small_table', -2.2, 1.5).put('chair', -2.75, 1.6, rot=90).put('small_table', 2.2, 1.5).put('chair', 2.8, 1.6, rot=-90).put('candle', -2.2, 1.5, .51).put('candle', 2.2, 1.5, .51).put('window', 0, 2.42, 1.3).put('curtains', 0, 2.3, 1.3).put('picture_frame', -1.5, 2.42, 1.7).put('picture_frame', 1.5, 2.42, 1.7).put('ceiling_lamp', -1.1, 1.0, 3.0).put('ceiling_lamp', 1.1, 1.0, 3.0); e.opt(('plant', 1.2, 2.1), ('vase', -2.2, 1.7, .51), None)
@EN('gym', 'Gym', 'bright_daytime', '#D9E8F5')
def f(e): e.floor('#4F5B73', 'tiles', '#5A6884').wall('#F2A65A', alts=('#6EC1E4', '#B7D968'), dado='#394159').put('treadmill', -2.3, 1.4, rot=20).put('barbell', 2.4, 1.9, sc=.8).put('big_ball', 1.5, 2.0).put('mirror', 0, 2.38, .3, sc=1.2).put('dumbbell', -.9, 2.1).put('dumbbell', -1.3, 2.2, rot=30); e.alive('punching_bag', 2.5, .9, .6); [e.a(box(1.5, .1, .1, .03), YL, (-1.6, 2.38, 2.2+.45*i)) for i in range(3)]
@EN('classroom', 'School classroom', 'bright_daytime', '#D8ECF7')
def f(e): e.floor('#D8B07A', 'planks', '#BC9460').wall('#F5E3B8', alts=('#BFE0D0', '#F2C2B8'), dado='#7FB8A4').put('blackboard', 0, 2.4, 1.15).put('school_desk', -2.4, 1.0, rot=10).put('school_desk', 2.4, 1.0, rot=-10).put('globe', -2.4, 1.0, .47).put('book', 2.4, 1.0, .47).put('bookshelf', 2.75, 2.2).put('wall_clock', 0, 2.42, 2.75).put('picture_frame', -2.2, 2.42, 1.8); e.opt(('plant', -1.7, 2.1), ('chart_board', -1.9, 2.0), None)
@EN('airport', 'Airport', 'bright_daytime', '#BFE3FA')
def f(e):
    e.floor('#DDE3EA', 'tiles', '#CBD4DE').a(box(7.4, .1, 4.6, .02), ('#BEE4FA', .3, 0, .5), (0, 2.6, 0)); [e.a(box(.1, .2, 4.6, .02), WH, (-3.4+1.36*i, 2.5, 0)) for i in range(6)]; e.a(box(7.4, .2, .14, .03), WH, (0, 2.5, 1.0)).a(box(7.4, .22, .7, .04), '#27365E', (0, 2.45, 3.2)); [e.a(box(.5, .04, .1, .01), ('#FFD166', .4, 0, 1.5), (-2.4+.95*i, 2.32, 3.5-.2*(i % 2))) for i in range(6)]
    e.a(capsule(.28, 2.6), WH, (-1.4, 2.95, 2.1), (0, 90, 0)).a(box(.5, .06, .7, .02), TL, (-1.1, 2.95, 2.2), (0, -30, 0)); e.put('bench', 2.4, 1.8).put('suitcase', -2.6, 1.9).put('backpack', 2.7, 1.75, .33); e.opt(('trolley', -1.9, 1.7), ('sign_arrow', -1.8, 1.9), ('plant', 1.4, 2.0))
@EN('railway_station', 'Railway station', 'cozy_evening', '#F7C9A0')
def f(e):
    e.floor('#B9AE9F', 'tiles', '#C7BDAF').a(box(7.4, .3, .05, .01), YL, (0, 1.5, 0)); e.a(box(9, 1., 1.9, .2, 3), '#3E7CB1', (0, 2.7, .3)); [e.a(box(.85, .06, .7, .06), ('#FFE9B0', .3, 0, .9), (-3+1.2*i, 2.19, 1.1)) for i in range(6)]; e.a(box(9, .04, .12, .02), YL, (0, 2.19, .8)); [e.a(cyl(.07, 3.6), '#8A3B2E', (x, 1.6, 0)) for x in (-2.7, 2.7)]; e.a(box(7.4, 2., .16, .04), '#A84A38', (0, 1.7, 3.55)); e.put('bench', -2.1, 1.1, rot=8).put('suitcase', 2.1, 1.3).put('wall_clock', 0, 1.0, 2.9); e.opt(('trolley', 2.3, .9), ('lamp_post', 2.4, 1.2), None); e.anchors['door'] = [0, 2.1, 0]
@EN('park', 'Public park', 'bright_daytime', '#A9DDF7', 'outdoor')
def f(e):
    e.floor('#8FCF6B').a(box(7.3, 1.1, .02, .008), '#E9D5A4', (0, -.4, 0)); [e.a(sphere(1, 24, 12), c, p, scale=s) for c, p, s in (('#79BE5C', (-2.2, 3.4, -.4), (2.6, 1.2, 1.3)), ('#86CC66', (2., 3.8, -.5), (3., 1.2, 1.7)))]; e.put('tree', -2.4, 1.6, sc=1.25).put('tree', 2.5, 1.9, sc=1.1).put('bench', 1.05, 1.5).put('bush', -1.2, 1.8).put('flower', -.6, 1.6).put('flower', -.35, 1.75, rot=30).put('lamp_post', .05, 1.9)
    [e.a(sphere(1, 18, 10), ('#FFFFFF', 1, 0, .25), p, scale=(.6*s, .2, .26*s)) for p, s in (((-1.4, 4, 3.6), 1), ((-1., 4, 3.75), .8), ((1.5, 4, 3.1), 1.2))]; e.opt(('fountain', -1.6, 1.9), ('pine_tree', -1.3, 2.2), ('bicycle', 2.2, .9))
@EN('city_street', 'City street', 'bright_daytime', '#BFE0F5', 'outdoor')
def f(e):
    e.floor('#6B7280').a(box(7.3, 1.9, .06, .02), '#C9CED6', (0, 1.4, 0)); [e.a(box(.6, .1, .01, .003), WH, (-3+1.2*i, -1.6, 0)) for i in range(6)]
    for x, c, h, w in ((-2.6, '#E07A5F', 3.4, 1.7), (-.9, '#F2CC8F', 4.2, 1.6), (.8, '#81B29A', 3.1, 1.7), (2.5, '#7A8CC2', 3.9, 1.6)):
        e.a(box(w, .5, h, .05), c, (x, 2.7, 0)); [e.a(box(.36, .04, .46, .02), ('#FFF0B8', .3, 0, .5), (x-.4+.8*i, 2.44, 1.35+.75*j)) for i in range(2) for j in range(int((h-1.5)/.75))]; e.a(box(w*.85, .3, .12, .03), RD if c != '#E07A5F' else TL, (x, 2.35, 1.05), (18, 0, 0)).a(box(.5, .04, .9, .02), WD, (x, 2.43, .05))
    e.put('lamp_post', -1.8, 1.7).put('hydrant', 1.6, 1.0).put('bin', -2.6, 1.3); e.opt(('traffic_light', 2.3, 1.2), ('bicycle', 2.2, 1.7), ('tree', 2.6, 1.7)); e.anchors['door'] = [0, 2.3, .06]
@EN('wedding_venue', 'Indian wedding venue', 'cozy_evening', '#F6B8A0')
def f(e): e.floor('#B3364B', 'tiles', '#C2455A').wall('#F3A65A', alts=('#D96B8F', '#7FB8A4'), stripes='#F7B877').put('mandap', 0, 1.6, sc=1.05); [e.put('garland', x, 2.4, z, sc=.8) for x, z in ((-2.3, 2.9), (2.3, 2.9), (0, 3.9))]; [e.put('string_lights', x, 2.3, z) for x, z in ((-1.9, 3.5), (1.9, 3.5))]; [e.put('diya', x, .95, 0) for x in (-1.9, -1.5, 1.5, 1.9)]; e.put('chair', -2.5, 1.7).put('chair', 2.5, 1.7).put('laddu_plate', 2.5, 1.65, .32); e.opt(('gift_big', -1.75, 1.7), ('plant', 1.75, 1.8), None)
@EN('indian_home', 'Indian family home', 'warm_indoor', '#FFE2B8')
def f(e): e.floor('#C2654A', 'tiles', '#CF7558').wall('#F6D187', alts=('#9ED2C6', '#F2A7A0'), dado='#3F9C94').put('sofa', -1.1, 1.8).put('tv', 1.7, 2.1, .55).put('desk', 1.7, 2.1, sc=.98).put('garland', 1.7, 2.38, 2.6, sc=.8).put('picture_frame', -1.5, 2.42, 1.8).put('picture_frame', -.75, 2.42, 1.95, sc=.8).put('rug', 0, -.2).put('plant', 2.75, 1.8, sc=1.2).put('wall_clock', .25, 2.42, 2.2).put('diya', 1.15, 2.0, .56); e.alive('ceiling_fan', 0, .6, 3.3, part='blades', speed=1.2); e.opt(('small_table', -2.7, 1.2), ('vase', 2.2, 1.95, .56), None); e.anchors['seat'] = [-1.1, 1.5, .4]
@EN('laboratory', 'Science laboratory', 'laboratory_lighting', '#D5F0EE')
def f(e): e.floor('#DCE9EC', 'tiles', '#C5DADF').wall('#A8D8D4', alts=('#C5CBEB', '#F2D6A8'), dado='#F4FAFA').put('counter', -2.1, 1.95).put('counter', 2.1, 1.95).put('flask', -2.5, 1.9, .61).put('beaker', -2.1, 1.95, .61).put('test_tubes', -1.65, 1.95, .61).put('microscope', 1.7, 1.95, .61).put('flask', 2.2, 2.0, .61).put('whiteboard', 0, 2.25, .1).put('tesla_coil', 2.8, 1.2).put('wall_clock', 1.9, 2.42, 2.3); e.a(box(1.5, .3, .05, .01), WH, (-2, 2.3, 1.7)); [e.put('jar', -2.5+.35*i, 2.3, 1.75) for i in range(4)]; e.opt(('computer', 2.6, 2.0, .61), ('globe', 2.6, 2.0, .61), None)
@EN('workshop', 'Inventor workshop', 'warm_indoor', '#F2D9B8')
def f(e): e.floor('#8C6A4A', 'planks', '#6F5238').wall('#B0714A', alts=('#6E8CA0', '#8E7CB5'), trim=WD).put('desk', -2.1, 1.9).put('desk', 2.1, 1.9).put('toolbox', -2.3, 1.9, .56).put('gear', -1.75, 1.8, .56).put('mini_robot', 1.8, 1.9, .56).put('spring', 2.4, 1.9, .56, sc=.8).put('ladder', 2.95, 1.6); e.a(box(2., .06, 1.1, .02), WL, (0, 2.42, 1.4)); [e.put(p, -.75+.3*i, 2.33, 1.55+.3*(i % 2)) for i, p in enumerate(('hammer', 'wrench', 'screwdriver', 'wrench', 'hammer', 'magnet'))]; [e.put('gear', x, 2.38, z, sc=s) for x, z, s in ((-1.9, 2.3, 2.6), (-2.6, 2.9, 1.8), (2.2, 2.5, 2.4))]; e.put('ceiling_lamp', 0, .9, 3.1); e.opt(('crate', 1., 1.95), ('box_big', -1., 1.95), None)
@EN('space_station', 'Space station', 'space_environment', '#0F1433', 'space')
def f(e):
    e.floor('#7E8AA8', 'tiles', '#8C98B6').wall('#C6CFE3', alts=('#B8D8D8', '#DCC8E3'), trim='#5B6884'); e.a(cyl(1.15, .12, .04, n=44), '#5B6884', (0, 2.47, 2.3), (90, 0, 0)).a(cyl(1., .13, .02, n=44), ('#141A44', .3), (0, 2.46, 2.3), (90, 0, 0)).a(sphere(1, 26, 14), ('#5FA8E8', .5, 0, .4), (.3, 2.36, 2.05), scale=(.42, .06, .42)); [e.a(sphere(.018, 8, 6), ('#FFFFFF', .4, 0, 4), (.8*math.cos(i*2.4)*(i/12), 2.32, 2.3+.8*math.sin(i*2.4)*(i/12))) for i in range(1, 13)]
    e.put('control_panel', -2.2, 2., sc=.9).put('control_panel', 2.2, 2., sc=.9); [e.a(tube([(-3.6, 2.35, z), (3.6, 2.35, z)], .06, 10), c, ) for z, c in ((3.8, OR), (4.0, TL))]; e.opt(('space_helmet', 1.2, 1.9), ('satellite', -1.2, 1.9), None)
@EN('alien_planet', 'Alien planet', 'space_environment', '#3B2470', 'space')
def f(e): e.floor('#C76BA8'); [e.a(sphere(1, 22, 12), c, p, scale=s) for c, p, s in (('#A9528F', (-2.4, 3.2, -.3), (2.2, 1.1, 1.6)), ('#93437F', (2.2, 3.4, -.3), (2.6, 1.1, 2.1)))]; [e.a(cyl(r, .02, .008), '#A9528F', (x, y, -.004)) for x, y, r in ((-1.6, -.9, .35), (1.4, -1.2, .28), (.9, .8, .4), (-.6, .9, .22))]; e.a(sphere(.7, 28, 16), ('#FFD98A', .7, 0, .5), (1.6, 5, 4.2)).a(torus(1.05, .06, 40, 8), ('#FFF0C8', .7, 0, .5), (1.6, 5, 4.2), (70, 15, 0)).a(sphere(.3, 20, 12), ('#8FE3D9', .7, 0, .5), (-1.4, 5, 4.6)); e.put('alien_plant', -2.3, 1.5, sc=1.3).put('alien_mushroom', 2.3, 1.6, sc=1.3).put('alien_mushroom', 1.6, 2.1, sc=.8).put('moon_rock', -1.4, 1.9).put('alien_plant', 2.9, 2.2); [e.a(sphere(.03, 8, 6), ('#FFFFFF', .4, 0, 4), (-3+.5*i, 5.5, 2.8+1.7*abs(math.sin(i*2.2)))) for i in range(14)]; e.opt(('ufo', -1., 2.3), ('moon_rock', .6, 2.), None)
@EN('haunted_house', 'Haunted house', 'haunted_comedy', '#2B2350')
def f(e): e.floor('#5B4A6E', 'planks', '#483A5A').wall('#6E5C96', alts=('#4F7A80', '#8A5A78'), trim='#3F3358', dado='#54457A').put('window', -1.7, 2.42, 1.4).put('mirror', 1.9, 2.25).put('candelabra', -2.6, 1.7, .5).put('small_table', -2.6, 1.7).put('pumpkin', 2.75, 1.6).put('armchair', -1.3, 1.9, sc=.9).put('cobweb', -3.45, 2.38, 4.2, sc=1.5).put('picture_frame', .2, 2.42, 1.8, sc=1.4).put('pumpkin', .9, 2.1, sc=.7); e.opt(('gravestone', .3, 2.1), ('bookshelf', .3, 2.2), None)
@EN('amusement_park', 'Miniature amusement park', 'bright_daytime', '#FFD3E0', 'outdoor')
def f(e): e.floor('#F4C98B').a(box(7.3, 1.2, .02, .008), '#F9E3BC', (0, -.4, 0)).put('ticket_booth', -2.4, 1.6).put('string_lights', -.9, 1.4, 3.3).put('string_lights', 2.2, 1.4, 3.3).put('bush', 2.9, 1.3).put('bush', -1.4, 2.0); e.alive('ferris_wheel', 1.0, 2.9, 0, sc=1.35, part='wheel', speed=.12); [e.a(sphere(1, 18, 10), ('#FFFFFF', 1, 0, .25), p, scale=(.6, .2, .26)) for p in ((-1.9, 4, 3.7), (-1.5, 4, 3.85))]; [e.a(cyl(.05, 3.4), WH, (x, 1.4, 0)) for x in (-2.5+.0, .7)]; e.opt(('carousel_horse', 2.5, 1.5), ('balloon', 2.4, 1.4), None)

def build(eid):
    r = REG[eid]; e = Env(eid); r['fn'](e); ob = e.m.build(); A = dict(center=[0, 0, 0], left=[-.8, 0, 0], right=[.8, 0, 0], far_left=[-1.5, 0, 0], far_right=[1.5, 0, 0], front=[0, -.9, 0], back=[0, .8, 0], off_left=[-3.1, 0, 0], off_right=[3.1, 0, 0])
    A.update({k: [round(float(x), 3) for x in v] for k, v in e.anchors.items()})
    return ob, dict(id=eid, name=r['name'], category=r['cat'], lighting=r['light'], sky=r['sky'], anchors=A, nav=dict(x=[-2.1, 2.1], y=[-1.4, .95]), cameraAnchor=[0, -6, 1.2], live=e.live, options=e.options, palettes=e.tint, dressing=sorted(set(e.dress)), supported=['locomotion', 'everyday', 'interaction', 'social', 'slapstick'], tris=int(sum(len(f)-2 for f in e.m.F)))
