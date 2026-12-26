"""Everybody this library has, as plain descriptions: change one or add one, then run person.py. Nobody here is a real person."""
import functools, numpy as np, wardrobe as w, paint
def tee(tint, sleeve=.78, hem=.80, stripes=None, band=None, print_=None, trim=True, **k):
    def make(fit, name): h = hem * fit.k; p = w.top(fit, name, tint, h, sleeve, **k); p['paint'] = paint.tee(h, sleeve, stripes, band, print_); p['trim'] = {'crew': {}} if trim else {}; return p
    return make
def jacket(tint, sleeve=1.93, hem=.81, gap=.035, rib=True, **k):
    def make(fit, name):
        h = hem * fit.k; op = lambda y: gap + np.maximum(0, y - 1.15 * fit.k) * .12; p = w.top(fit, name, tint, h, sleeve, **{**dict(wide=.026, loose=.022, puff=.55, neck=.02, opening=op, stiff=14, bend=1.2, mass=.3, grow=.05), **k}); p['paint'] = paint.jacket(h, sleeve, op, rib); p['trim'] = {'collar': {}}; return p
    return make
def shirt(tint, sleeve=.80, hem=.80, check=None, flowers=None, **k):
    """buttoned, with a collar"""
    def make(fit, name): h = hem * fit.k; p = w.top(fit, name, tint, h, sleeve, **{**dict(wide=.016, loose=.026, neck=.01, stiff=10, bend=.5), **k}); p['paint'] = paint.shirt(h, sleeve, check, flowers and (lambda A, L: paint.flowers(A, L, flowers))); p['trim'] = {'collar': dict(stand=.022, fall=.042)}; return p
    return make
def jeans(tint, waist=1.0, end=.070, wash=.5, **k):
    def make(fit, name): a, e = waist * fit.k, end * fit.k; p = w.trousers(fit, name, tint, a, e, **k); p['paint'] = paint.jeans(e, a, wash); return p
    return make
def slacks(tint, waist=1.0, end=.070, crease=True, **k):
    def make(fit, name): a, e = waist * fit.k, end * fit.k; p = w.trousers(fit, name, tint, a, e, **{**dict(bend=1., mass=.25), **k}); p['paint'] = paint.slacks(e, a, crease); return p
    return make
PEOPLE = {
    # the one the player is when nobody else was chosen: a young man, field jacket over a T-shirt
    'survivor_young_man': dict(dead=True, sex='male', band='young', height=1.75, muscle=.58, weight=.40, age=.06, sleeve=1.93, hair='crop', seed=3, shoes='#8d8b86',
        face={'head/head-oval': .7, 'cheek/*-cheek-bones-incr': .35, 'nose/nose-scale-horiz-decr': .35, 'eyes/*-eye-scale-incr': .35, 'chin/chin-width-decr': .3, 'chin/chin-prominent-incr': .25, 'nose/nose-hump-incr': .2, 'head/head-scale-horiz-decr': .6, 'cheek/*-cheek-volume-decr': .35, 'eyebrows/eyebrows-trans-down': .25},
        skin=dict(stubble=.55, weather=.35), dyes=dict(jacket=['#8d9470', '#4f6280', '#a08a68', '#55585c', '#8b5a4c'], tee=['#d8d6cf', '#d6c8a4', '#8fa8b4', '#b87868'], jeans=['#8fa3c4', '#647390', '#b3a88e']),
        wear=dict(jeans=jeans('#8fa3c4', leg=.074), tee=tee('#d8d6cf'), jacket=jacket('#8d9470'))),
    'survivor_young_woman': dict(dead=True, sex='female', band='young', height=1.62, muscle=.45, weight=.38, age=.0, sleeve=1.93, hair='tied', seed=5, shoes='#a8a39b',
        face={'head/head-oval': .8, 'eyes/*-eye-scale-incr': .45, 'nose/nose-scale-horiz-decr': .4, 'chin/chin-width-decr': .35, 'cheek/*-cheek-volume-incr': .15, 'mouth/mouth-scale-horiz-decr': .2},
        skin=dict(weather=.3, tone=-.15, makeup=.1), dyes=dict(jacket=['#8c6a5c', '#6c7a72', '#5d6478', '#a59a84', '#7d6f82'], tee=['#cfcabf', '#59616b', '#b9a7a0', '#7f8f86'], jeans=['#7587a3', '#565c68', '#a09c90']),
        wear=dict(jeans=jeans('#7587a3', leg=.066, waist=1.01), tee=tee('#cfcabf'), jacket=jacket('#8c6a5c', gap=.03))),
    'survivor_middle_man': dict(dead=True, sex='male', band='middle', height=1.71, muscle=.52, weight=.60, age=.38, sleeve=1.93, hair='part', seed=7, shoes='#6a5c50', recede=.5,
        face={'head/head-square': .6, 'cheek/*-cheek-bones-incr': .3, 'eyes/*-eye-bag-incr': .5, 'nose/nose-scale-horiz-incr': .3, 'mouth/mouth-angles-down': .25, 'chin/chin-width-incr': .3, 'eyes/*-eye-eyefold-down': .35, 'neck/neck-double-incr': .3},
        skin=dict(stubble=.8, weather=.7, tone=.18, old=.28, grey=.22, recede=.5), dyes=dict(jacket=['#5f6a7a', '#7b7462', '#6b5a4c', '#66706a'], tee=['#b8b2a6', '#4f5a55', '#8a5b50'], jeans=['#7d7668', '#5a5d64', '#8b8573']),
        wear=dict(jeans=slacks('#7d7668', leg=.080), tee=tee('#b8b2a6'), jacket=jacket('#5f6a7a', gap=.04))),
    'survivor_middle_woman': dict(dead=True, sex='female', band='middle', height=1.58, muscle=.45, weight=.56, age=.36, sleeve=1.93, hair='bob', seed=9, shoes='#7a7470',
        face={'head/head-round': .7, 'eyes/*-eye-bag-incr': .35, 'nose/nose-scale-vert-decr': .25, 'cheek/*-cheek-volume-incr': .3, 'mouth/mouth-lowerlip-volume-incr': .2},
        skin=dict(weather=.4, old=.22, grey=.10, hair=(38, 26, 20)), dyes=dict(jacket=['#7c8a6e', '#8f7a6a', '#6a7690', '#8c6474'], tee=['#d2cdc2', '#6b6a72', '#a88f86'], jeans=['#565a66', '#7b7466', '#46505e']),
        wear=dict(jeans=slacks('#565a66', leg=.074), tee=tee('#d2cdc2'), jacket=jacket('#7c8a6e', gap=.035))),
    'survivor_old_man': dict(dead=True, sex='male', band='old', height=1.65, muscle=.38, weight=.42, age=.92, sleeve=1.93, hair='thin', seed=11, shoes='#4f463e', recede=1.,
        face={'head/head-rectangular': .5, 'cheek/*-cheek-inner-decr': .4, 'eyes/*-eye-bag-incr': .6, 'nose/nose-scale-vert-incr': .3, 'ears/*-ear-scale-incr': .4, 'eyes/*-eye-eyefold-down': .5},
        skin=dict(stubble=.5, weather=.8, tone=.25, old=.9, grey=.85, recede=1.), dyes=dict(jacket=['#75705f', '#5f6b74', '#7a6552'], tee=['#d9d6cc', '#9aa49c', '#7c8798'], jeans=['#5d5a54', '#6e6a5c', '#4a505a']),
        wear=dict(jeans=slacks('#5d5a54', leg=.082), tee=tee('#d9d6cc'), jacket=jacket('#75705f', gap=.04))),
    'survivor_old_woman': dict(dead=True, sex='female', band='old', height=1.53, muscle=.40, weight=.55, age=.90, sleeve=1.93, hair='perm', seed=13, shoes='#5b5058',
        face={'head/head-round': .6, 'eyes/*-eye-bag-incr': .5, 'mouth/mouth-angles-down': .2, 'cheek/*-cheek-volume-incr': .2, 'eyes/*-eye-eyefold-down': .4},
        skin=dict(weather=.6, old=.85, grey=.72, tone=.08), dyes=dict(jacket=['#80606c', '#5f7480', '#7f7458'], tee=['#c9bfb4', '#8e9aa6'], jeans=['#4d4a52', '#5f5a4e']),
        wear=dict(jeans=slacks('#4d4a52', leg=.080), tee=tee('#c9bfb4'), jacket=jacket('#80606c', gap=.035))),
    # passers-by, dressed for the heat
    'student_man': dict(dead=True, extras=True, size=1024, sex='male', band='young', height=1.73, muscle=.5, weight=.34, age=.0, sleeve=.78, hair='fringe', seed=21, shoes='#c9c6bf',
        face={'head/head-oval': .5, 'eyes/*-eye-scale-incr': .2, 'nose/nose-scale-vert-decr': .2, 'chin/chin-width-decr': .2, 'cheek/*-cheek-volume-incr': .2},
        skin=dict(stubble=.2, weather=.1, tone=-.1), dyes=dict(tee=['#4c5a70', '#d5d2ca', '#8a3f3a', '#3f4a42', '#c2a25a', '#7f93a5'], jeans=['#4f5f7c', '#8fa3c4', '#3c3f47', '#a39c86']),
        wear=dict(jeans=jeans('#4f5f7c', leg=.070, wash=.3), tee=tee('#4c5a70', band=(1.18, 1.25, '#e6e2d6')))),
    'office_woman': dict(dead=True, extras=True, size=1024, sex='female', band='young', height=1.60, muscle=.42, weight=.42, age=.06, sleeve=.72, hair='long', seed=23, shoes='#b8aca2',
        face={'head/head-invertedtriangular': .4, 'eyes/*-eye-scale-incr': .4, 'nose/nose-scale-horiz-decr': .3, 'mouth/mouth-upperlip-volume-incr': .25, 'chin/chin-prominent-incr': .1},
        skin=dict(weather=.05, tone=-.25, makeup=.7, hair=(44, 28, 20)), dyes=dict(tee=['#b7c3cc', '#d8cfc6', '#c79c94', '#8fa89a', '#5d5f70'], jeans=['#4a4d58', '#8c8270', '#35383f']),
        wear=dict(jeans=slacks('#4a4d58', leg=.064, waist=1.02), tee=shirt('#b7c3cc', sleeve=.72, hem=.82))),
    'uncle': dict(dead=True, extras=True, size=1024, sex='male', band='middle', height=1.68, muscle=.45, weight=.78, age=.45, sleeve=.86, hair='crop', seed=25, shoes='#58504a', recede=.4,
        face={'head/head-round': .8, 'head/head-fat-incr': .5, 'nose/nose-scale-horiz-incr': .5, 'eyes/*-eye-bag-incr': .4, 'neck/neck-double-incr': .6, 'mouth/mouth-lowerlip-volume-incr': .3},
        skin=dict(stubble=.9, weather=.8, tone=.3, old=.35, grey=.3, recede=.4), dyes=dict(tee=['#6f8a7a', '#8796a8', '#a38a5e', '#8a5e56', '#c5c2b6'], jeans=['#6b6455', '#4e525a', '#7d7462']),
        wear=dict(jeans=slacks('#6b6455', leg=.086), tee=shirt('#6f8a7a', sleeve=.86, check=[('#d8d6c4', .72, .034), ('#4a5a58', .90, .068)]))),
    'auntie': dict(dead=True, extras=True, size=1024, sex='female', band='middle', height=1.56, muscle=.42, weight=.68, age=.5, sleeve=.82, hair='perm', seed=27, shoes='#6e5e62',
        face={'head/head-round': .7, 'cheek/*-cheek-volume-incr': .4, 'nose/nose-scale-horiz-incr': .2, 'eyes/*-eye-bag-incr': .4, 'mouth/mouth-angles-up': .2},
        skin=dict(weather=.4, old=.35, grey=.12, makeup=.3, hair=(46, 30, 24)), dyes=dict(tee=['#c8b2c0', '#a9bccb', '#d6c59a', '#9fb39a'], jeans=['#3f4048', '#6a5f58', '#4c5668']),
        wear=dict(jeans=slacks('#3f4048', leg=.080), tee=shirt('#c8b2c0', sleeve=.82, flowers=('#a8506a', '#6a8a62')))),
    'grandpa': dict(dead=True, extras=True, size=1024, sex='male', band='old', height=1.62, muscle=.35, weight=.36, age=1., sleeve=.74, hair='thin', seed=29, shoes='#6a6056', recede=1.,
        face={'head/head-oval': .5, 'cheek/*-cheek-inner-decr': .6, 'eyes/*-eye-bag-incr': .7, 'eyes/*-eye-eyefold-down': .5, 'nose/nose-hump-incr': .4},
        skin=dict(stubble=.6, weather=.9, tone=.35, old=1., grey=1., recede=1.), dyes=dict(tee=['#e0ddd4', '#b9c0bd', '#a8a08c'], jeans=['#58585c', '#77705e']),
        wear=dict(jeans=slacks('#58585c', leg=.084), tee=tee('#e0ddd4', sleeve=.74))),
    'grandma': dict(dead=True, extras=True, size=1024, sex='female', band='old', height=1.50, muscle=.38, weight=.60, age=1., sleeve=.95, hair='tied', seed=31, shoes='#54484c',
        face={'head/head-round': .5, 'eyes/*-eye-bag-incr': .6, 'mouth/mouth-angles-down': .3, 'eyes/*-eye-eyefold-down': .5},
        skin=dict(weather=.7, old=1., grey=.95, tone=.15), dyes=dict(tee=['#8f8aa6', '#a88a88', '#7f9a9a'], jeans=['#45424a', '#5a5248']),
        wear=dict(jeans=slacks('#45424a', leg=.082), tee=shirt('#8f8aa6', sleeve=.95, flowers=('#d8cfe0', '#5f6a78')))),
    'worker': dict(dead=True, extras=True, size=1024, sex='male', band='middle', height=1.74, muscle=.72, weight=.50, age=.24, sleeve=.80, hair='crop', hair_=dict(puff=.007), seed=33, shoes='#8a7a62',
        face={'head/head-square': .7, 'cheek/*-cheek-bones-incr': .5, 'nose/nose-hump-incr': .3, 'chin/chin-prominent-incr': .3, 'eyes/*-eye-scale-decr': .2},
        skin=dict(stubble=.9, weather=1., tone=.42, old=.15), dyes=dict(tee=['#5a6470', '#a89f8c', '#7c4a40', '#47574c'], jeans=['#66707c', '#7d7055', '#454b56']),
        wear=dict(jeans=jeans('#66707c', leg=.078, wash=.6), tee=tee('#5a6470', stripes=(.05, .35, '#c9c4b4')))),
    'shopkeeper': dict(dead=True, extras=True, size=1024, sex='female', band='middle', height=1.61, muscle=.46, weight=.48, age=.28, sleeve=.74, hair='bob', seed=35, shoes='#9a928c',
        face={'head/head-oval': .6, 'eyes/*-eye-scale-incr': .2, 'nose/nose-scale-vert-incr': .15, 'cheek/*-cheek-bones-incr': .25},
        skin=dict(weather=.25, old=.12, makeup=.35, tone=.05), dyes=dict(tee=['#c9765c', '#dcd6ca', '#6f8f9c', '#b59a5a'], jeans=['#5b6b86', '#8f96a0', '#4b4a50']),
        wear=dict(jeans=jeans('#5b6b86', leg=.068, waist=1.01, wash=.35), tee=tee('#c9765c', sleeve=.74))),
}
def describe(name): return dict(PEOPLE[name], name=name)
