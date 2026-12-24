"""Five original pieces and the band's stings.   blender -b -P songs.py -- <out> title|saltback|kiln|mercy|widow|stings"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from band import *
import time

G2 = ('gl', 'gr')


def finish(S, name, parts, out, wetd=.5):
    """parts: name -> (process, level dB, pan, stem)."""
    kit_room = room(.75, 5, 9000, pre=.004)
    a, b = np.zeros((2, S.n)), np.zeros((2, S.n))
    dr = S.tr['drums'].x
    rm = S.tr['room'].run(lambda x: conv(x, kit_room)[:, :x.shape[1]], 1.).x
    dr = dr / dr.std() + rm / rm.std() * wetd
    P = np.concatenate([dr[:, -n_(1):], dr, dr[:, :n_(1)]], 1)
    P = squash(P / P.std() * .14, -20, 3.2, .010, 2)[:, n_(1):-n_(1)]
    a += level(P, -15.5)
    for k, (fn, lv, p, stem) in parts.items():
        if k not in S.tr or np.abs(S.tr[k].x).max() == 0:
            print('empty part', k)
            continue
        if fn:
            S.tr[k].run(fn)
        y = level(st(S.tr[k].x, p), lv)
        if stem == 'a':
            a += y
        else:
            b += y
    a, b = master(a, b)
    m = a + b
    print('SONG', name, 'bpm', S.bpm, 'bars', S.bars, 'length %.3f s' % (S.n / SR), 'peak %.3f' % np.abs(m).max(), 'rms %.1f dB' % (20 * np.log10(m.std())), 'lead stem %.1f dB' % (20 * np.log10(b.std() + 1e-9)), flush=True)
    H, T = n_(.5), n_(1.)
    for q, x, br in (('a', a, '144k'), ('b', b, '112k')):
        x = np.concatenate([x[:, -H:], x, x[:, :T]], 1)
        save('%s_%s' % (name, q), x, out, 'mp3', br)
    open(os.path.join(out, name + '.len'), 'w').write(str(S.n))


# ================================================================================================ SALTBACK HIGHWAY: surf guitar at the speed of a bad decision
def saltback(out):
    S = Song(172, 64, seed=11)
    K = Kit(4, tight=.9)
    am, g, f, e, c, dm = ('A2', 'C3', 'E3', 'A3'), ('G2', 'B2', 'D3', 'G3'), ('F2', 'A2', 'C3', 'F3'), ('E2', 'B2', 'E3', 'G#3'), ('C3', 'E3', 'G3', 'C4'), ('D3', 'F3', 'A3', 'D4')
    surf = dict(k='x.......x.x.....', s='....x.x.....X...', r='x.x.x.x.x.x.x.x.')
    punk = dict(k='x.......x.x...x.', s='....X.......X...', o='x.x.x.x.x.x.x.x.')
    toms = dict(k='x...x...x...x...', T='x.xx..x.x.xx..x.', f='..x...x...x...x.', s='............x...')

    def rhythm(bar, ch, root, kind):
        r = midi(root)
        if kind == 'twang':                      # clean off-beat chops
            for s in (2, 6, 10, 14):
                S.chord(G2, bar, s, ch, 1.5, vel=.8, up=s % 4 == 2, bright=7500, t60=2.)
        elif kind == 'drive':                    # down-picked eighths
            for s in range(0, 16, 2):
                S.chord(G2, bar, s, (r, r + 7, r + 12), 2, mute=s % 8 not in (0, 6), vel=1.05 if s % 8 == 0 else .85)
        elif kind == 'open':
            S.chord(G2, bar, 0, (r, r + 7, r + 12, r + 16 if ch in (g, f, c, e) else r + 15), 6)
            S.chord(G2, bar, 6, (r, r + 7, r + 12), 4, vel=.9)
            S.chord(G2, bar, 10, (r, r + 7, r + 12), 6, vel=.95)

    def low(bar, root, walk=None):
        r = midi(root)
        S.bass(bar, [(i * 2, r + d, 2) for i, d in enumerate(walk or (0, 0, 12, 0, 7, 7, 12, 7))])

    T1 = [[(0, 'A4', 3), (4, 'C5', 2), (6, 'B4', 2), (8, 'A4', 3), (12, 'E4', 4)], [(0, 'A4', 3), (4, 'C5', 2), (6, 'D5', 2), (8, 'E5', 8)],
          [(0, 'D5', 3), (4, 'B4', 2), (6, 'C5', 2), (8, 'D5', 3), (12, 'G4', 4)], [(0, 'B4', 3), (4, 'D5', 2), (6, 'C5', 2), (8, 'B4', 8)],
          [(0, 'C5', 3), (4, 'A4', 2), (6, 'B4', 2), (8, 'C5', 3), (12, 'F4', 4)], [(0, 'A4', 3), (4, 'C5', 2), (6, 'B4', 2), (8, 'A4', 4), (12, 'G#4', 4)],
          [(0, 'B4', 3), (4, 'G#4', 2), (6, 'A4', 2), (8, 'B4', 2), (10, 'C5', 2), (12, 'B4', 4)], [(0, 'E5', 7, -2), (8, 'G#4', 4), (12, 'B4', 4)]]
    T1e = [[(0, 'E4', 2), (2, 'F4', 2), (4, 'G#4', 2), (6, 'A4', 2), (8, 'B4', 2), (10, 'C5', 2), (12, 'D5', 2), (14, 'B4', 2)], [(0, 'E5', 15, -1)]]
    T2 = [[(0, 'E5', 8), (8, 'G5', 8)], [(0, 'E5', 4), (4, 'D5', 4), (8, 'C5', 8)], [(0, 'D5', 8), (8, 'G5', 8)], [(0, 'D5', 4), (4, 'C5', 4), (8, 'B4', 8)],
          [(0, 'C5', 8), (8, 'F5', 8)], [(0, 'E5', 4), (4, 'D5', 4), (8, 'C5', 4), (12, 'A4', 4)], [(0, 'B4', 8), (8, 'E5', 8)], [(0, 'G#5', 4), (4, 'F5', 4), (8, 'E5', 8)]]
    R1 = [(0, 'E3', 2), (2, 'E3', 2), (4, 'F3', 2), (6, 'E3', 2), (8, 'G#3', 3), (12, 'F3', 2), (14, 'E3', 2)]
    R2 = [(0, 'E3', 2), (2, 'E3', 2), (4, 'F3', 2), (6, 'E3', 2), (8, 'D3', 3), (12, 'E3', 4)]
    R3 = [(0, 'G#3', 4), (4, 'A3', 4), (8, 'B3', 4), (12, 'C4', 2), (14, 'B3', 2)]
    prog = [('A1', am), ('A1', am), ('G1', g), ('G1', g), ('F1', f), ('F1', f), ('E1', e), ('E1', e)]
    progB = [('C2', c), ('C2', c), ('G1', g), ('G1', g), ('F1', f), ('F1', f), ('E1', e), ('E1', e)]

    for b in range(8):                                                    # 0-7 riff over toms
        S.lead('twang', b, R3 if b == 7 else (R2 if b % 2 else R1), vel=.95, pos=.08)
        S.drums(K, b, toms if b < 7 else dict(k='x...x...x...x...'))
        S.bass(b, [(i * 2, 'E1' if i % 4 != 3 else 'F1', 2) for i in range(8)])
        if b >= 4:
            S.chord(G2, b, 0, ('E2', 'B2', 'E3'), 14, vel=.8)
    S.fill(K, 7, 'ssttTTff', 8, 1)
    S.drums(K, 0, dict(c='X...............'))
    for rep in range(2):                                                  # 8-23 theme
        for b in range(8):
            B = 8 + rep * 8 + b
            r, ch = prog[b]
            S.drums(K, B, dict(surf, **(dict(c='x...............') if b % 4 == 0 else {})))
            low(B, r)
            rhythm(B, ch, r.replace('1', '2'), 'twang' if rep == 0 else 'drive')
            S.lead('twang', B, T1e[b - 6] if rep and b >= 6 else T1[b], vel=1., pos=.08)
            if rep:
                S.lead('high', B, T1e[b - 6] if b >= 6 else T1[b], vel=.8, oct=12)
        S.fill(K, 15 + rep * 8, 'sstsTTfF', 8, 1)
    for b in range(8):                                                    # 24-31 the big tune, tremolo picked
        r, ch = progB[b]
        S.drums(K, 24 + b, dict(k='x.....x.x.x.....', s='....X.......X..o', r='x.x.x.x.x.x.x.x.', C='X...............' if b % 2 == 0 else ''))
        low(24 + b, r, (0, 0, 0, 7, 12, 12, 7, 7))
        rhythm(24 + b, ch, r.replace('1', '2') if r != 'C2' else 'C3', 'open')
        S.lead('high', 24 + b, T2[b], trem=1, vel=1.)
        S.lead('twang', 24 + b, T2[b], oct=-12, vel=.9)
    S.fill(K, 31, 'stTsTfsF', 8, 1)
    for b in range(8):                                                    # 32-39 garage
        B = 32 + b
        S.drums(K, B, dict(punk, c='X...............' if b % 4 == 0 else ''))
        q = R3 if b == 7 else (R2 if b % 2 else R1)
        S.riff(G2, B, [(s, n, d, 'm' if d < 3 and s % 8 else 'a') for s, n, d in q], oct=-12)
        S.bass(B, [(s, midi(n) - 24 + 12 * (midi(n) - 24 < 28), d) for s, n, d in q])
        S.lead('high', B, [(0, 'E5', 6, -3), (8, 'G#5', 4), (12, 'F5', 4)] if b % 4 == 1 else ([(0, 'E5', 2), (2, 'F5', 2), (4, 'E5', 2), (6, 'D5', 2), (8, 'B4', 8, 1)] if b % 4 == 3 else []), vel=.9)
        if b % 4 in (0, 2):
            S.lead('twang', B, [(0, 'E4', 14, 5)], vel=.6)
    S.fill(K, 39, 'sssstttTTTffFFFF', 0, 1)
    for rep in range(2):                                                  # 40-55 theme, everybody in
        for b in range(8):
            B = 40 + rep * 8 + b
            r, ch = prog[b]
            S.drums(K, B, dict(k='x.....x.x.x...x.', s='....X..o.o..X...', o='x.x.x.x.x.x.x.x.', c='X...............' if b % 4 == 0 else '', w='x...x...x...x...' if rep else ''))
            low(B, r, (0, 0, 12, 12, 7, 7, 10 if ch is not e else 8, 7))
            rhythm(B, ch, r.replace('1', '2'), 'drive')
            S.lead('twang', B, T1[b], vel=1., pos=.08)
            S.lead('high', B, (T1 if not rep else T2 if b < 6 else T1e + T1e)[b if b < 6 or not rep else b - 6], oct=12 if not rep or b >= 6 else 0, vel=.9, trem=0 if not rep or b >= 6 else 1)
        S.fill(K, 47 + rep * 8, 'ssttssTTssffFFFF' if rep else 'sstsTTfF', 0 if rep else 8, 1)
    for b, (r, ch) in enumerate([('D2', dm), ('D2', dm), ('A1', am), ('A1', am), ('F1', f), ('F1', f), ('E1', e), ('E1', e)]):     # 56-63 round the headland
        B = 56 + b
        S.drums(K, B, toms if b < 6 else dict(k='x.x.x.x.x.x.x.x.', s='x.x.x.x.xxxxxxxx' if b == 7 else 'x...x...x...x...'), vel=1.)
        low(B, r, (0, 0, 0, 0, 7, 7, 0, 0))
        S.chord(G2, B, 0, ch, 15, vel=.9)
        S.lead('twang', B, [[(0, 'D4', 4), (4, 'F4', 4), (8, 'A4', 8, -1)], [(0, 'D5', 6), (6, 'C5', 2), (8, 'A4', 8)], [(0, 'C5', 4), (4, 'B4', 4), (8, 'A4', 8)], [(0, 'E4', 14, -2)],
                            [(0, 'F4', 4), (4, 'A4', 4), (8, 'C5', 8)], [(0, 'F5', 6), (6, 'E5', 2), (8, 'C5', 8)], [(0, 'B4', 16, -1)], [(0, 'E5', 16, -4)]][b], vel=1.)
    sp = spring(1.8, 3)
    trem = lambda x: x * (1 - .28 * (.5 + .5 * np.sin(TAU * 8.6 * tt(x.shape[-1]))))
    finish(S, 'saltback', dict(
        bass=(lambda x: sat(eq(x / np.abs(x).max(), [(30, -18), (60, 2), (110, 2), (400, 0), (900, 4), (2400, 0), (6000, -24)]), 2.2, .1), -18.5, 0, 'a'),
        gl=(lambda x: amp(x, 21, cab=CAB), -21.5, -.85, 'a'), gr=(lambda x: amp(x, 20, 150, 2, cab=CAB_BRIGHT), -21.5, .85, 'a'),
        twang=(lambda x: verb(echo(trem(clean(x, 1.9)), .105, .2, .22, False), sp, .34), -18.0, 0, 'a'),
        high=(lambda x: verb(echo(clean(x, 2.6), .262, .35, .28), sp, .30), -20.5, 0, 'b')), out, .42)


# ================================================================================================ KILN CANYON: a shuffle with sunstroke
def kiln(out):
    S = Song(140, 48, steps=12, seed=21)
    K = Kit(9, tight=1.1, boom=1.25, wood=.94)
    sh = dict(k='x....xx....x', s='...X.....X..', h='x.xx.xx.xx.x')
    shr = dict(k='x....xx..x.x', s='...X.....X..', r='x.xx.xx.xx.x')
    hf = dict(k='x..........x', s='......X.....', r='x..x..x..x..')
    A = [(0, 'A2', 2, 'a'), (2, 'A2', 1, 'm'), (3, 'C3', 2), (5, 'A2', 1, 'm'), (6, 'D3', 2), (8, 'D#3', 1), (9, 'D3', 2), (11, 'C3', 1)]
    Bx = [(0, 'A2', 2, 'a'), (2, 'A2', 1, 'm'), (3, 'G2', 2), (5, 'A2', 1, 'm'), (6, 'A2', 1, 'm'), (8, 'C3', 1), (9, 'A2', 3)]
    tr = lambda L, k: [(q[0], midi(q[1]) + k) + tuple(q[2:]) for q in L]
    D, Dx = tr(A, 5), tr(Bx, 5)
    turn = [[(0, 'E3', 2, 'a'), (2, 'E3', 1, 'm'), (3, 'G3', 2), (5, 'E3', 1, 'm'), (6, 'A3', 2), (8, 'A#3', 1), (9, 'A3', 2), (11, 'G3', 1)], [(0, 'D3', 2, 'a'), (2, 'D3', 1, 'm'), (3, 'C3', 2), (5, 'D3', 1, 'm'), (6, 'D3', 1, 'm'), (8, 'F3', 1), (9, 'D3', 3)],
            [(0, 'C3', 3, 'a'), (3, 'C3', 1, 'm'), (5, 'D3', 1), (6, 'D#3', 3, 'a'), (9, 'D3', 3)], [(0, 'A2', 2, 'a'), (3, 'C3', 2), (5, 'C#3', 1), (6, 'E3', 2, 'a'), (9, 'G3', 1), (10, 'G#3', 1), (11, 'E3', 1)]]
    twelve = [A, Bx, A, Bx, D, Dx, A, Bx] + turn
    sl = 'slide'
    L1 = {0: [(6, 'E4', 2, -2), (8, 'G4', 1), (9, 'A4', 3, -2)], 1: [(0, 'A4', 6), (8, 'G4', 1), (9, 'E4', 3)], 2: [(6, 'C5', 3, -2), (9, 'A4', 2), (11, 'G4', 1)], 3: [(0, 'A4', 9, -1)], 4: [(3, 'D5', 5, -3), (8, 'C5', 1), (9, 'A4', 3)], 5: [(0, 'C5', 2), (2, 'D5', 7, -2)],
          6: [(6, 'E5', 5, -2), (11, 'D5', 1)], 7: [(0, 'C5', 3), (3, 'A4', 6, -1)], 8: [(0, 'E5', 5, -4), (5, 'D5', 1), (6, 'B4', 3), (9, 'G4', 3)], 9: [(0, 'D5', 5, -2), (5, 'C5', 1), (6, 'A4', 3), (9, 'F4', 3)], 10: [(0, 'D#5', 3, -1), (3, 'D5', 3), (6, 'C5', 3), (9, 'A4', 3)], 11: [(0, 'A4', 9, -5)]}
    solo = {0: [(0, 'A4', 2, -2), (2, 'C5', 1), (3, 'D5', 2), (5, 'D#5', 1), (6, 'E5', 5, -2), (11, 'G5', 1)], 1: [(0, 'A5', 5, -2), (5, 'G5', 1), (6, 'E5', 2), (8, 'D5', 1), (9, 'C5', 2), (11, 'A4', 1)], 2: [(0, 'C5', 2, -1), (2, 'A4', 1), (3, 'C5', 2), (5, 'D5', 1), (6, 'E5', 2), (8, 'D5', 1), (9, 'E5', 3, -2)],
            3: [(0, 'G5', 2, -2), (2, 'E5', 1), (3, 'G5', 2), (5, 'A5', 1), (6, 'C6', 6, -3)], 4: [(0, 'D6', 5, -2), (5, 'C6', 1), (6, 'A5', 2), (8, 'G5', 1), (9, 'F5', 2), (11, 'D5', 1)], 5: [(i, n, 1) for i, n in enumerate(('D5', 'F5', 'G5', 'A5', 'G5', 'F5', 'D5', 'F5', 'G5', 'A5', 'C6', 'A5'))],
            6: [(0, 'E5', 2, -2), (2, 'G5', 1), (3, 'E5', 2), (5, 'D5', 1), (6, 'C5', 2), (8, 'A4', 1), (9, 'C5', 3, -1)], 7: [(0, 'D#5', 2), (2, 'D5', 1), (3, 'C5', 2), (5, 'A4', 1), (6, 'G4', 2), (8, 'A4', 4, -2)], 8: [(i, n, 1) for i, n in enumerate(('E5', 'G5', 'B5', 'G5', 'E5', 'G5', 'B5', 'D6', 'B5', 'G5', 'E5', 'D5'))],
            9: [(i, n, 1) for i, n in enumerate(('D5', 'F5', 'A5', 'F5', 'D5', 'F5', 'A5', 'C6', 'A5', 'F5', 'D5', 'C5'))], 10: [(0, 'C6', 3, -3), (3, 'A5', 3), (6, 'D#5', 3, -1), (9, 'D5', 3)], 11: [(0, 'A5', 11, -5)]}

    def bas(bar, seq):
        S.bass(bar, [(q[0], midi(q[1]) - 12, q[2]) for q in seq])

    def org(bar, notes, steps=12, vel=1.):
        for i, m in enumerate(notes):
            S.track('organ').put(organ(m, S.len(steps), seed=i), S.at(bar, 0), vel)

    for b in range(4):                                                   # 0-3 one guitar, one boot
        S.riff(G2 if b > 1 else ('gl',), b, twelve[b])
        S.drums(K, b, dict(m='x..x..x..x..', x='...x.....x..' if b > 1 else '', h='x.xx.xx.xx.x' if b > 1 else ''))
        if b > 1:
            bas(b, twelve[b])
    S.fill(K, 3, 'ssTTfF', 6, 1)
    for b in range(12):                                                  # 4-15 verse
        S.riff(G2, 4 + b, twelve[b])
        bas(4 + b, twelve[b])
        S.drums(K, 4 + b, dict(sh, c='X...........' if b in (0, 4, 8) else ''))
        S.lead(sl, 4 + b, L1.get(b, []), vel=.95, vib=26)
        S.lead('high', 4 + b, [(q[0], midi(q[1]) + 12) + tuple(q[2:]) for q in L1.get(b, [])] if b >= 4 else [], vel=.7)
    S.fill(K, 15, 'ssstttTTTffF', 0, 1)
    ch = [('C3', 'C4'), ('G2', 'B3'), ('D3', 'D4'), ('A2', 'C4')] * 2
    for b, (r, _) in enumerate(ch):                                      # 16-23 chorus
        B = 16 + b
        m = midi(r)
        S.riff(G2, B, [(0, m, 5, 'a'), (5, m, 1, 'm'), (6, m, 3, 'a'), (9, m, 2), (11, m + (3 if r == 'A2' else 2), 1)])
        S.bass(B, [(i * 1.5 if 0 else s, m - 12 + d, 2) for i, (s, d) in enumerate(((0, 0), (2, 0), (3, 0), (5, 7), (6, 0), (8, 0), (9, 7), (11, 10)))])
        S.drums(K, B, dict(shr, C='X...........' if b % 2 == 0 else '', w='x..x..x..x..'))
        org(B, {'C3': ('C4', 'E4', 'G4'), 'G2': ('B3', 'D4', 'G4'), 'D3': ('A3', 'D4', 'F#4'), 'A2': ('A3', 'C4', 'E4')}[r])
        S.lead(sl, B, [[(0, 'G4', 5, -2), (6, 'C5', 6, -2)], [(0, 'B4', 5), (6, 'D5', 6, -3)], [(0, 'F#5', 5, -4), (6, 'D5', 3), (9, 'A4', 3)], [(0, 'C5', 9, -1)], [(0, 'E5', 5, -2), (6, 'G5', 6, -3)], [(0, 'D5', 5, -1), (6, 'B4', 6)], [(0, 'A4', 3), (3, 'D5', 3), (6, 'F#5', 6, -2)], [(0, 'E5', 11, -4)]][b], vel=1., vib=30)
        S.lead('high', B, [(s, n, 1) for s, n in zip(range(0, 12, 1), [midi(q) + 12 for q in {'C3': ('C4', 'E4', 'G4'), 'G2': ('B3', 'D4', 'G4'), 'D3': ('A3', 'D4', 'F#4'), 'A2': ('A3', 'C4', 'E4')}[r]] * 4)], vel=.6)
    S.fill(K, 23, 'ssTssTttTTfF', 0, 1)
    for b in range(12):                                                  # 24-35 solo
        S.riff(G2, 24 + b, twelve[b], vel=.95)
        bas(24 + b, twelve[b])
        S.drums(K, 24 + b, dict(shr if b >= 4 else sh, c='X...........' if b % 4 == 0 else ''))
        S.lead('high', 24 + b, solo[b], vel=1.05, vib=30)
        if b >= 8:
            S.lead(sl, 24 + b, L1.get(b, []), vel=.8)
    S.fill(K, 35, 'sssTTTfffFFF', 0, 1)
    for b in range(8):                                                   # 36-43 heat haze, half time
        B = 36 + b
        r = ['A2', 'A2', 'F2', 'G2'][b % 4]
        S.chord(G2, B, 0, (r, midi(r) + 7, midi(r) + 12), 11.5, vel=1.)
        S.bass(B, [(0, midi(r) - 12, 5), (6, midi(r) - 12, 3), (9, midi(r) - 5, 3)])
        S.drums(K, B, dict(hf, c='X...........' if b % 4 == 0 else '', f='.........xx.' if b % 2 else ''))
        org(B, {'A2': ('A3', 'C4', 'E4'), 'F2': ('A3', 'C4', 'F4'), 'G2': ('B3', 'D4', 'G4')}[r])
        S.lead(sl, B, [[(0, 'E5', 11, -7)], [(0, 'D5', 3), (3, 'C5', 3), (6, 'A4', 6, -1)], [(0, 'C5', 11, -3)], [(0, 'B4', 6), (6, 'G4', 6)], [(0, 'A5', 11, -5)], [(0, 'G5', 3), (3, 'E5', 3), (6, 'C5', 6, -2)], [(0, 'F5', 6, -1), (6, 'E5', 6)], [(0, 'D5', 11, -2)]][b], vib=34)
        S.lead('high', B, [[(0, 'A4', 11)], [], [(0, 'F4', 6), (6, 'A4', 6)], [(0, 'G4', 11)]][b % 4], vel=.7)
    for b in range(4):                                                   # 44-47 climb out
        S.riff(G2, 44 + b, [(s, 'E2' if b < 2 else 'E3', 1 if s % 3 else 2, 'm' if s % 3 else 'a') for s in (0, 2, 3, 5, 6, 8, 9, 11)])
        S.bass(44 + b, [(s, 'E2', 1.4) for s in (0, 2, 3, 5, 6, 8, 9, 11)])
        S.drums(K, 44 + b, dict(k='x..x..x..x..', s=('...x.....x..', '...x.....x..', 'x..x..x..x..', 'x.xx.xxxxxxx')[b], f='x.xx.xx.xx.x'))
        S.lead(sl, 44 + b, [[(0, 'E4', 11, -12)], [(0, 'G4', 11, -3)], [(0, 'B4', 11, -4)], [(0, 'E5', 11, -5)]][b], vib=20)
        S.lead('high', 44 + b, [[], [], [(0, 'B5', 11, -4)], [(0, 'E6', 11, -5)]][b])
    ir = room(1.6, 41, 5000, pre=.02)
    finish(S, 'kiln', dict(
        bass=(lambda x: sat(eq(x / np.abs(x).max(), [(30, -12), (55, 3), (110, 3), (400, 0), (800, 4), (2000, 0), (5000, -24)]), 3.2, .15), -17.5, 0, 'a'),
        gl=(lambda x: amp(x, 30, 105, 1, bias=.22), -19.5, -.9, 'a'), gr=(lambda x: amp(x, 28, 120, 3, cab=CAB, bias=.18), -19.5, .9, 'a'),
        organ=(lambda x: verb(sat(x / np.abs(x).max(), 2.6, .1), ir, .15), -26, -.2, 'a'),
        slide=(lambda x: verb(echo(amp(x, 20, 160, 4), .214, .3, .24), ir, .22), -19.0, 0, 'a'),
        high=(lambda x: verb(echo(amp(x, 28, 220, 5), .321, .35, .28), ir, .20), -19.5, .15, 'b')), out, .55)


# ================================================================================================ PORT MERCY: machines in the rain
def mercy(out):
    S = Song(140, 56, seed=31)
    K = Kit(14, tight=1.25, boom=1.1, wood=1.03)
    V = [('F#1', ('F#3', 'A3', 'C#4')), ('D1', ('F#3', 'A3', 'D4')), ('A1', ('E3', 'A3', 'C#4')), ('E1', ('E3', 'G#3', 'B3'))]
    C = [('B1', ('F#3', 'B3', 'D4')), ('D1', ('F#3', 'A3', 'D4')), ('F#1', ('F#3', 'A3', 'C#4')), ('C#2', ('F3', 'G#3', 'C#4'))]
    four = dict(k='x...x...x...x...', x='....x.......x...', s='....X.......X...', h='..x...x...x...x.', j='x.xxx.xxx.xxx.xx')
    brk = dict(k='x.....x...x.....', s='....X..o.o..X..o', h='x.x.x.x.x.x.x.x.', j='.x.x.x.x.x.x.x.x')

    def acid(bar, root, pat='x.xxx.xxx.xxx.xx', oct_=(3, 7, 11, 14), cut=None):
        r = midi(root)
        r += 12 if r < 28 else 0
        for i, c_ in enumerate(pat):
            if c_ == 'x':
                y = saw(r + (12 if i in oct_ else 0), S.len(1) * .92, (-7, 6), i)
                S.track('acid').put(fades(y, .002, .012), S.at(bar, i, .0008), 1. if i % 4 == 0 else .8)
                S.track('sub').put(fades(np.sin(TAU * hz(r) * tt(n_(S.len(1) * .95))), .003, .012), S.at(bar, i, .0008))

    def pad(bar, notes, bars=2, vel=1.):
        for i, m in enumerate(notes):
            y = saw(m, S.len(16 * bars) + .3, (-14, -6, 0, 7, 13), 50 + i)
            S.track('pad').put(fades(y, .25, .35), S.at(bar, 0, 0), vel)

    def arp(bar, notes, vel=1., up=12):
        q = [midi(n) + up for n in notes]
        q = q + [q[0] + 12]
        for i, j in enumerate((0, 2, 1, 3, 2, 0, 3, 1, 0, 2, 1, 3, 2, 3, 1, 2)):
            m = q[j]
            n = n_(.30)
            t = tt(n)
            y = np.sin(TAU * hz(m) * t + 2.6 * np.exp(-t / .05) * np.sin(TAU * hz(m) * 2 * t)) * decay(n, .26)
            S.track('arp').put(fades(y, .001, .02), S.at(bar, i, .001), vel * (1. if i % 4 == 0 else .7))

    def syn(bar, seq, vel=1.):
        for q in seq:
            y = saw(q[1], S.len(q[2]) + .10, (-6, 5), 7, (.06, q[3]) if len(q) > 3 else None)
            y = bend(y, None, 5.4, 16, .18)
            S.track('syn').put(fades(y, .008, .09), S.at(bar, q[0], .001), vel)

    tune = [[(0, 'F#5', 3, -5), (4, 'E5', 2), (6, 'D5', 4), (10, 'C#5', 2), (12, 'B4', 4)], [(0, 'B4', 3), (4, 'C#5', 2), (6, 'D5', 10)], [(0, 'A5', 3, -7), (4, 'F#5', 2), (6, 'E5', 4), (10, 'D5', 2), (12, 'E5', 4)], [(0, 'F#5', 6), (8, 'A4', 8)],
            [(0, 'C#5', 3), (4, 'D5', 2), (6, 'E5', 4), (10, 'F#5', 2), (12, 'A5', 4)], [(0, 'G#5', 4), (4, 'F#5', 4), (8, 'E5', 4), (12, 'C#5', 4)], [(0, 'F5', 6, -2), (6, 'G#5', 10)], [(0, 'C#6', 4, -4), (4, 'B5', 4), (8, 'G#5', 4), (12, 'F5', 4)]]
    call = [[(0, 'C#5', 6, -2), (8, 'F#5', 2), (10, 'E5', 2), (12, 'C#5', 4)], [(4, 'B4', 2), (6, 'C#5', 10)], [(0, 'D5', 6), (8, 'F#5', 2), (10, 'E5', 2), (12, 'D5', 4)], [(4, 'C#5', 2), (6, 'A4', 10)], [(0, 'C#5', 6), (8, 'E5', 2), (10, 'F#5', 2), (12, 'A5', 4)], [(0, 'E5', 14)], [(0, 'B4', 6), (8, 'E5', 2), (10, 'F#5', 2), (12, 'G#5', 4)], [(0, 'E5', 4), (4, 'D5', 4), (8, 'B4', 8)]]

    def chug(bar, root, heavy=False):
        r = midi(root)
        r += 12 if r < 38 else 0
        if heavy:
            S.riff(G2, bar, [(0, r, 3, 'a'), (3, r, 1, 'm'), (4, r, 1, 'm'), (6, r, 2, 'a'), (8, r, 1, 'm'), (9, r, 1, 'm'), (10, r, 2, 'a'), (12, r, 1, 'm'), (14, r, 2, 'a')])
        else:
            S.riff(G2, bar, [(i, r, 1, 'm') for i, q in enumerate('x.xxx.xxx.xxx.xx') if q == 'x'], power=False)

    for b in range(8):                                                   # 0-7 streetlights
        r, n = V[b // 2]
        acid(b, r, 'x..x..x...x..x..' if b < 4 else 'x.xxx.xxx.xxx.xx', (3, 13))
        arp(b, n, .9)
        if b % 2 == 0:
            pad(b, n)
        S.drums(K, b, dict(k='x...x...x...x...', j='..x...x...x...x.') if b < 4 else dict(four, s=''))
    S.fill(K, 7, 'ssssssss', 8, 1, .8)
    for rep in range(2):                                                 # 8-23 verse
        for b in range(8):
            B = 8 + rep * 8 + b
            r, n = V[b // 2]
            acid(B, r)
            S.drums(K, B, dict(four, c='X...............' if b % 8 == 0 else ''))
            if b % 2 == 0:
                pad(B, n)
            if rep:
                chug(B, r)
                arp(B, n, .8)
            syn(B, call[b], .95 if rep else .8)
        S.fill(K, 15 + rep * 8, 'xsxsxxss' if rep == 0 else 'ssttssTTssffssFF', 8 if rep == 0 else 0, 1)
    for rep in range(2):                                                 # 24-39 chorus
        for b in range(8):
            B = 24 + rep * 8 + b
            r, n = C[b // 2]
            acid(B, r)
            chug(B, r, True)
            S.drums(K, B, dict(brk if rep == 0 else four, C='X...............' if b % 4 == 0 else '', o='..x...x...x...x.' if rep else ''))
            if b % 2 == 0:
                pad(B, n, 2, 1.15)
            syn(B, tune[b], 1.)
            arp(B, n, .7 if rep == 0 else 1., 24)
        S.fill(K, 31 + rep * 8, 'ssTTssff', 8, 1)
    for b in range(8):                                                   # 40-47 under the bridge
        r, n = [('F#1', V[0][1]), ('F#1', V[0][1]), ('D1', V[1][1]), ('E1', V[3][1])][b // 2]
        B = 40 + b
        S.drums(K, B, dict(k='x.........x.....', s='........X.......', j='x.x.x.x.x.x.x.x.', f='............x.x.' if b % 2 else ''))
        acid(B, r, 'x.....x...x.....', ())
        arp(B, n, 1., 12)
        if b % 2 == 0:
            pad(B, n, 2, 1.3)
        syn(B, [[(0, 'F#4', 14, 7)], [(8, 'A4', 8)], [(0, 'C#5', 14, -4)], [(8, 'B4', 4), (12, 'A4', 4)], [(0, 'F#4', 14)], [(8, 'D5', 8, -2)], [(0, 'E5', 14, -3)], [(0, 'G#5', 15, -4)]][b], .9)
    for b in range(8):                                                   # 48-55 last block before the docks
        r, n = V[b // 2]
        B = 48 + b
        acid(B, r)
        chug(B, r, b >= 4)
        S.drums(K, B, dict(four, c='X...............' if b % 4 == 0 else '', o='..x...x...x...x.'))
        if b % 2 == 0:
            pad(B, n)
        arp(B, n, 1.)
        syn(B, call[b], 1.)
    S.fill(K, 55, 'ssssttttTTTTFFFF', 0, 1)
    ir = room(2.2, 51, 6500, pre=.018)
    kick = S.tr['drums'].x.mean(0)
    wob = lambda x: sweep(x, 420 + 1500 * (.5 + .5 * np.sin(TAU * np.arange(len(x)) / SR / (S.bar / SR * 8))) ** 1.5 + 260, .7)
    # the whole city leans back when the kick lands
    trig = Track(S.n)
    for b in range(S.bars):
        for q in range(4):
            trig.put(np.hanning(n_(.03)), S.at(b, q * 4, 0))
    tw = trig.x[0]
    for k in ('pad', 'acid', 'sub'):
        S.tr[k].x = duck(S.tr[k].x, tw, .62 if k == 'pad' else .45, .17)
    finish(S, 'mercy', dict(
        sub=(None, -20.5, 0, 'a'), acid=(lambda x: sat(wob(x) / 1.2, 2.2, .1), -17.5, 0, 'a'),
        pad=(lambda x: verb(np.stack([sweep(x, 1500, .1), sweep(np.roll(x, n_(.011)), 1700, .1)]), ir, .25), -23.5, 0, 'a'),
        gl=(lambda x: amp(x, 26, 120, 2), -21.5, -.9, 'a'), gr=(lambda x: amp(x, 26, 130, 3), -21.5, .9, 'a'),
        arp=(lambda x: verb(echo(x, 60. / 140 * .75, .42, .40, True, 5200), ir, .30), -26, .25, 'b'),
        syn=(lambda x: verb(echo(sat(sweep(x, 3400, .35), 1.6), 60. / 140 * .75, .38, .30), ir, .28), -18.0, 0, 'b')), out, .5)


# ================================================================================================ WIDOW'S PASS: double kick above the tree line
def widow(out):
    S = Song(176, 64, seed=41)
    K = Kit(19, tight=.95, boom=.95)
    P = [('D2', ('D4', 'F4', 'A4')), ('A#1', ('D4', 'F4', 'A#3')), ('F2', ('C4', 'F4', 'A3')), ('C2', ('C4', 'E4', 'G3')), ('G1', ('D4', 'G4', 'A#3')), ('A#1', ('D4', 'F4', 'A#3')), ('A1', ('C#4', 'E4', 'A3')), ('A1', ('C#4', 'E4', 'A3'))]
    skank = dict(k='x...x...x...x...', s='..x...x...x...x.', r='x...x...x...x...')
    dbl = dict(k='xxxxxxxxxxxxxxxx', s='....X.......X...', c='', r='x...x...x...x...')
    drive = dict(k='x..x..x.x..x..x.', s='....X.......X...', h='x.x.x.x.x.x.x.x.')
    half = dict(k='x.....x...x.....', s='........X.......', r='x...x...x...x...')
    M = [[(0, 'D5', 3), (4, 'E5', 2), (6, 'F5', 4), (10, 'E5', 2), (12, 'D5', 4)], [(0, 'D5', 3), (4, 'C5', 2), (6, 'D5', 2), (8, 'A#4', 8)], [(0, 'A4', 3), (4, 'C5', 2), (6, 'F5', 4), (10, 'E5', 2), (12, 'C5', 4)], [(0, 'E5', 4), (4, 'D5', 4), (8, 'C5', 8)],
         [(0, 'A#4', 3), (4, 'D5', 2), (6, 'G5', 4), (10, 'F5', 2), (12, 'D5', 4)], [(0, 'F5', 4), (4, 'E5', 2), (6, 'D5', 2), (8, 'A#4', 4), (12, 'D5', 4)], [(0, 'C#5', 3), (4, 'E5', 2), (6, 'A5', 4), (10, 'G5', 2), (12, 'E5', 4)], [(0, 'A5', 8, -2), (8, 'C#5', 4), (12, 'E5', 4)]]
    H = [[(0, 'F5', 3), (4, 'G5', 2), (6, 'A5', 4), (10, 'G5', 2), (12, 'F5', 4)], [(0, 'F5', 3), (4, 'E5', 2), (6, 'F5', 2), (8, 'D5', 8)], [(0, 'C5', 3), (4, 'E5', 2), (6, 'A5', 4), (10, 'G5', 2), (12, 'E5', 4)], [(0, 'G5', 4), (4, 'F5', 4), (8, 'E5', 8)],
         [(0, 'D5', 3), (4, 'F5', 2), (6, 'A#5', 4), (10, 'A5', 2), (12, 'F5', 4)], [(0, 'A5', 4), (4, 'G5', 2), (6, 'F5', 2), (8, 'D5', 4), (12, 'F5', 4)], [(0, 'E5', 3), (4, 'G5', 2), (6, 'C#6', 4), (10, 'A#5', 2), (12, 'G5', 4)], [(0, 'C#6', 8, -2), (8, 'E5', 4), (12, 'G5', 4)]]

    def gallop(bar, root, tail=None):
        r = midi(root)
        r += 12 if r < 38 else 0
        s = [(0, r, 2, 'a'), (2, r, 1, 'm'), (3, r, 1, 'm'), (4, r, 2, 'm'), (6, r, 1, 'm'), (7, r, 1, 'm'), (8, r, 2, 'a'), (10, r, 1, 'm'), (11, r, 1, 'm')]
        S.riff(G2, bar, s + (tail or [(12, r, 2, 'm'), (14, r, 1, 'm'), (15, r, 1, 'm')]))
        S.bass(bar, [(q[0], midi(root) + (12 if midi(root) < 28 else 0), q[2]) for q in s + (tail or [(12, r, 2), (14, r, 1), (15, r, 1)])])

    def hold(bar, root):
        r = midi(root)
        r += 12 if r < 38 else 0
        S.riff(G2, bar, [(0, r, 8, 'a'), (8, r, 4), (12, r, 4)])
        S.bass(bar, [(i, midi(root) + (12 if midi(root) < 28 else 0), 1) for i in range(0, 16)], vel=.9)

    def voices(bar, notes, bars=1, vow='a', vel=1.):
        for i, m in enumerate(notes):
            S.track('choir').put(choir(midi(m), S.len(16 * bars), vow, i), S.at(bar, 0, 0), vel)

    tails = [None, [(12, 'C3', 2, 'a'), (14, 'C#3', 2, 'a')], None, [(12, 'F3', 2, 'a'), (14, 'E3', 2, 'a')]]
    for b in range(8):                                                   # 0-7 the road goes up
        gallop(b, 'D2', tails[b % 4])
        S.drums(K, b, dict(drive if b >= 4 else dict(k='x...x...x...x...', f='x.xxx.xxx.xxx.xx'), c='X...............' if b % 4 == 0 else ''))
        if b % 4 == 0:
            voices(b, ('D3', 'A3', 'D4') if b == 0 else ('D3', 'A3', 'F4'), 4, 'o', .9)
    S.fill(K, 7, 'ssTTffFF', 8, 1)
    for rep in range(2):                                                 # 8-23 the tune
        for b in range(8):
            B = 8 + rep * 8 + b
            r, n = P[b]
            gallop(B, r)
            S.drums(K, B, dict(skank if rep == 0 else dbl, c='X...............' if b % 4 == 0 else ''))
            S.lead('lead', B, M[b], vel=1., vib=20)
            if rep:
                S.lead('harm', B, H[b], vel=1., vib=20)
                voices(B, n, 1, 'a', .8)
        S.fill(K, 15 + rep * 8, 'ssttTTff' if rep == 0 else 'ssssttttTTTTffFF', 8 if rep == 0 else 0, 1)
    for b in range(8):                                                   # 24-31 open sky
        r, n = [P[1], P[2], P[3], P[0], P[1], P[2], P[6], P[7]][b]
        B = 24 + b
        hold(B, r)
        S.drums(K, B, dict(dbl, C='X.......x.......', r=''))
        voices(B, n, 1, 'a', 1.1)
        S.lead('lead', B, [[(0, 'F5', 8), (8, 'D5', 8)], [(0, 'C5', 8), (8, 'F5', 8)], [(0, 'E5', 8), (8, 'G5', 8)], [(0, 'F5', 4), (4, 'E5', 4), (8, 'D5', 8)], [(0, 'F5', 8), (8, 'A#5', 8, -2)], [(0, 'A5', 8), (8, 'F5', 8)], [(0, 'E5', 8), (8, 'A5', 8)], [(0, 'C#6', 15, -4)]][b], vel=1.)
        S.lead('harm', B, [[(i, n_2, 1) for i, n_2 in enumerate(([midi(q) + 12 for q in n] + [midi(n[0]) + 24]) * 4)]][0], vel=.65, vib=0)
    S.fill(K, 31, 'ssttTTffssttTTFF', 0, 1)
    for b in range(8):                                                   # 32-39 whiteout, half time
        B = 32 + b
        r = ['D2', 'D2', 'A#1', 'C2'][b % 4]
        S.riff(G2, B, [(0, midi(r) + (12 if midi(r) < 38 else 0), 14, 'a')] if b % 2 == 0 else [(0, midi(r) + (12 if midi(r) < 38 else 0), 6, 'a'), (6, 'D3', 1, 'm'), (7, 'D3', 1, 'm'), (8, 'F3', 4, 'a'), (12, 'E3', 4, 'a')])
        S.bass(B, [(0, midi(r) + (12 if midi(r) < 28 else 0), 8), (8, midi(r) + (12 if midi(r) < 28 else 0), 8)])
        S.drums(K, B, dict(half, c='X...............' if b % 2 == 0 else '', T='............x...', f='..............x.'))
        voices(B, {'D2': ('D3', 'A3', 'F4'), 'A#1': ('D3', 'A#3', 'F4'), 'C2': ('E3', 'C4', 'G4')}[r], 1, 'o', 1.3)
        S.lead('lead', B, [[(0, 'A4', 14, -2)], [(8, 'F4', 4), (12, 'G4', 4)], [(0, 'A#4', 14, -1)], [(0, 'G4', 8), (8, 'E4', 8)], [(0, 'D5', 14, -5)], [(8, 'E5', 4), (12, 'F5', 4)], [(0, 'D5', 14)], [(0, 'C5', 8), (8, 'E5', 8)]][b], vib=26)
    S.fill(K, 39, 'ssssssssssssssss', 0, 1, .8)
    for rep in range(2):                                                 # 40-55 the tune again, over the top
        for b in range(8):
            B = 40 + rep * 8 + b
            r, n = P[b]
            (gallop if b % 2 == 0 else hold)(B, r)
            S.drums(K, B, dict(dbl if rep else skank, C='X...............' if b % 2 == 0 else ''))
            S.lead('lead', B, M[b], vel=1.)
            S.lead('harm', B, H[b], vel=1.)
            voices(B, n, 1, 'a', 1.)
        S.fill(K, 47 + rep * 8, 'sstTsstTsstTffFF', 0, 1)
    for b in range(8):                                                   # 56-63 down the other side
        B = 56 + b
        gallop(B, ['D2', 'D2', 'F2', 'C2'][b % 4], tails[b % 4] if b % 4 < 2 else None)
        S.drums(K, B, dict(drive if b < 4 else dbl, c='X...............' if b % 4 == 0 else ''))
        S.lead('harm', B, [(i, m_, 1) for i, m_ in enumerate({0: ('D5', 'F5', 'A5', 'F5'), 1: ('D5', 'G5', 'A#5', 'G5'), 2: ('C5', 'F5', 'A5', 'F5'), 3: ('C5', 'E5', 'G5', 'E5')}[b % 4] * 4)], vel=.9, vib=0)
        if b % 4 == 0:
            voices(B, ('D3', 'A3', 'D4'), 4, 'o', 1.)
    S.fill(K, 63, 'ssttssTTssffFFFF', 0, 1)
    ir = room(2.4, 61, 6000, pre=.022)
    finish(S, 'widow', dict(
        bass=(lambda x: sat(eq(x / np.abs(x).max(), [(30, -18), (60, 1), (110, 2), (300, 0), (900, 5), (2600, 3), (6000, -20)]), 3., .1), -18.5, 0, 'a'),
        gl=(lambda x: amp(x, 34, 130, -1), -18.5, -.95, 'a'), gr=(lambda x: amp(x, 34, 140, 0), -18.5, .95, 'a'),
        choir=(lambda x: verb(eq(x, [(100, -20), (250, 0), (3000, 2), (9000, -8)]), ir, .45), -22.0, 0, 'a'),
        lead=(lambda x: verb(echo(amp(x, 30, 240, 5), 60. / 176 * .75, .3, .22), ir, .2), -19.0, -.12, 'a'),
        harm=(lambda x: verb(echo(amp(x, 28, 260, 5), 60. / 176 * .75, .3, .22), ir, .2), -19.5, .3, 'b')), out, .45)


# ================================================================================================ the garage, after hours
def title(out):
    S = Song(92, 24, seed=51, swing=.34)
    K = Kit(24, tight=1.2, boom=1.35, wood=.92)
    R = [[(0, 'E2', 2), (3, 'G2', 1), (4, 'A2', 2), (7, 'A#2', 1), (8, 'A2', 2), (10, 'G2', 2), (12, 'E2', 3)], [(0, 'E2', 2), (3, 'G2', 1), (4, 'A2', 2), (6, 'G2', 1), (8, 'E2', 2), (11, 'D2', 1), (12, 'E2', 4, -1)]]
    stomp = dict(m='x.......x.......', x='....x.......x...')
    grv = dict(k='x......xx.x.....', s='....X.......X...', h='x.x.x.x.x.x.x.x.')
    ch = [('E2', ('E3', 'G3', 'B3')), ('G2', ('D3', 'G3', 'B3')), ('A2', ('E3', 'A3', 'C#4')), ('C3', ('E3', 'G3', 'C4')), ('E2', ('E3', 'G3', 'B3')), ('G2', ('D3', 'G3', 'B3')), ('A2', ('E3', 'A3', 'C#4')), ('B2', ('D#3', 'F#3', 'B3'))]
    sl = [[(4, 'B4', 4, -2), (8, 'D5', 2), (10, 'B4', 2), (12, 'A4', 4)], [(0, 'G4', 12, -1)], [(4, 'E5', 4, -2), (8, 'D5', 2), (10, 'B4', 6, -1)], [(0, 'A4', 4), (4, 'G4', 4), (8, 'E4', 8, 3)]]
    for b in range(24):
        q = R[b % 2]
        S.lead('bari', b, q, vel=1. if b < 16 else .7, pos=.09, vib=8)
        S.drums(K, b, stomp if b < 8 else dict(grv, c='X...............' if b % 8 == 0 else '', r='' if b < 16 else 'x.x.x.x.x.x.x.x.', **({} if b < 16 else dict(h=''))))
        if b >= 4:
            S.bass(b, [(s, midi(n) - 0 if midi(n) >= 40 else midi(n) + 0, d) for s, n, d, *_ in q], vel=.9)
        if 8 <= b < 16:
            for i, m in enumerate(('E3', 'B3', 'D4') if b % 4 < 2 else ('E3', 'A3', 'C#4')):
                S.track('organ').put(organ(m, S.len(16), seed=i), S.at(b, 0), .8)
            S.lead('slide', b, sl[b % 4], vib=30)
        if b >= 16:
            r, n = ch[b - 16]
            S.chord(G2, b, 0, (r, midi(r) + 7, midi(r) + 12), 7)
            S.chord(G2, b, 7, (r, midi(r) + 7, midi(r) + 12), 1, mute=True)
            S.chord(G2, b, 8, (r, midi(r) + 7, midi(r) + 12), 7.5, vel=.9)
            for i, m in enumerate(n):
                S.track('organ').put(organ(m, S.len(16), seed=i), S.at(b, 0), 1.)
            S.lead('slide', b, [[(0, 'E5', 7, -2), (8, 'G5', 8, -1)], [(0, 'D5', 7), (8, 'B4', 8, 2)], [(0, 'C#5', 7, -2), (8, 'E5', 8, -3)], [(0, 'G5', 5, -2), (5, 'E5', 3), (8, 'C5', 8)], [(0, 'B4', 7, -3), (8, 'E5', 8)], [(0, 'G5', 7, -5), (8, 'D5', 8)], [(0, 'E5', 7, -2), (8, 'A5', 8, -5)], [(0, 'F#5', 7), (8, 'D#5', 8, 3)]][b - 16], vib=32)
    S.fill(K, 7, 'TTff', 12, 1)
    S.fill(K, 15, 'ssTTffFF', 8, 1)
    S.fill(K, 23, 'fF', 14, 1)
    ir, sp = room(1.8, 71, 4500, pre=.02), spring(1.8, 8)
    tr = lambda x: x * (1 - .45 * (.5 + .5 * np.sin(TAU * 6.1 * tt(x.shape[-1]))))
    finish(S, 'title', dict(
        bass=(lambda x: sat(eq(x / np.abs(x).max(), [(30, -12), (55, 3), (110, 2), (400, 0), (900, 2), (2500, -4), (6000, -28)]), 2., .1), -19.5, 0, 'a'),
        bari=(lambda x: verb(tr(clean(x, 2.6)), sp, .30), -17.0, -.12, 'a'),
        gl=(lambda x: amp(x, 26, 110, 2, bias=.2), -20.5, -.9, 'a'), gr=(lambda x: amp(x, 25, 120, 3, bias=.2), -20.5, .9, 'a'),
        organ=(lambda x: verb(sat(x / np.abs(x).max(), 2.2, .1), ir, .2), -25.5, .25, 'a'),
        slide=(lambda x: verb(echo(amp(x, 17, 170, 4), .245, .3, .25), ir, .28), -19.5, .1, 'b')), out, .6)


# ================================================================================================ stings: the band counts you in, and has opinions about how it went
def stings(out):
    K = Kit(4)
    ir = room(.9, 81, 7000)

    def shot(sec, fn, name, gain=22, peak=.95):
        S = Song(120, 1, seed=61)
        S.n = n_(sec + .5)
        S.bar = 2. * SR
        fn(S)
        y = np.zeros((2, S.n))
        for nm, p in (('gl', -.8), ('gr', .8)):
            if nm in S.tr:
                y += pan(amp(S.tr[nm].x[0], gain, 120, 2), p) * .5
        if 'bass' in S.tr:
            y += pan(sat(S.tr['bass'].x[0] / np.abs(S.tr['bass'].x).max(), 2.4), 0) * .42
        if 'lead' in S.tr:
            y += verb(echo(amp(S.tr['lead'].x[0], 24, 220, 5), .19, .3, .22), ir, .2) * .42
        if 'clean' in S.tr:
            y += verb(clean(S.tr['clean'].x[0], 1.5), ir, .35) * .8
        if 'drums' in S.tr:
            d = S.tr['drums'].x
            y += d / np.abs(d).max() * .75 + conv(S.tr['room'].x, ir)[:, :S.n] * .30
        e = np.clip((S.n / SR - tt(S.n)) / .4, 0, 1)
        y = y * e
        y = y / (follow(hp(y[0], 130), .06).max() + 1e-9) * .30
        save(name, limit(y, peak), out)
        print('STING', name, '%.2f s' % (S.n / SR), 'peak %.2f' % np.abs(limit(y, peak)).max())

    def cnt(S):
        S.chord(G2, 0, 0, ('E2', 'B2', 'E3'), 2.6, mute=True, vel=1.2)
        S.bass(0, [(0, 'E1', 2)])
        for q in 'kfs':
            K.play(S.track('drums', 2), S.track('room', 2), 0, q, 1. if q != 's' else .5)

    def go(S):
        S.chord(G2, 0, 0, ('E2', 'B2', 'E3', 'G#3'), 14, vel=1.)
        S.bass(0, [(0, 'E1', 14)])
        for q in 'kscC':
            K.play(S.track('drums', 2), S.track('room', 2), 0, q, 1.)

    def win(S):
        for s, r, d in ((0, 'A2', 1.6), (2, 'A2', 1.6), (4, 'D3', 3.5), (8, 'C3', 1.6), (10, 'D3', 1.6), (12, 'E3', 14)):
            S.chord(G2, 0, s, (r, midi(r) + 7, midi(r) + 12, midi(r) + 16), d, vel=1.)
            S.bass(0, [(s, midi(r) - 12, d)])
            for q in ('kc' if d > 2 else 'ks'):
                K.play(S.track('drums', 2), S.track('room', 2), S.at(0, s), q, 1.)
        S.fill(K, 0, 'ssTTffFF', 14, .5)
        S.lead('lead', 0, [(4, 'F#5', 3.5, -2), (8, 'G5', 1.6), (10, 'A5', 1.6), (12, 'B5', 13, -3)], vib=34)

    def lose(S):
        for s, r, d in ((0, 'E3', 3.4), (4, 'D#3', 3.4), (8, 'D3', 3.4), (12, 'C#3', 12)):
            S.chord(G2, 0, s, (r, midi(r) + 7, midi(r) + 12), d, vel=1.)
            S.bass(0, [(s, midi(r) - 12, d)])
            K.play(S.track('drums', 2), S.track('room', 2), S.at(0, s), 'k', 1.)
            K.play(S.track('drums', 2), S.track('room', 2), S.at(0, s), 's' if s < 12 else 'c', .9)
        S.lead('lead', 0, [(0, 'G5', 3.4), (4, 'F#5', 3.4), (8, 'F5', 3.4), (12, 'E5', 12, 1)], vib=60)
        for k in ('gl', 'gr', 'lead'):              # and somebody leans on the tremolo arm
            x = S.tr[k].x
            r = np.interp(tt(S.n), [0, 2.0, 3.3], [1, 1, .52])
            S.tr[k].x = np.stack([warp(c, r) for c in x])

    def up(S):
        for i, (m, a) in enumerate((('E5', 0), ('B5', .055))):
            y = string(midi(m), .5, 2.2, .18, 9000, .5, i)
            S.track('clean').put(fades(y, 0, .1), n_(a), .8)

    for fn, sec, nm in ((cnt, .5, 'beep'), (go, 2.3, 'go'), (win, 3.4, 'win'), (lose, 3.2, 'lose'), (up, .7, 'up')):
        shot(sec, fn, nm)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    os.makedirs(a[0], exist_ok=True)
    for p in a[1:]:
        t0 = time.time()
        globals()[p](a[0])
        print('DONE', p, '%.1f s' % (time.time() - t0), flush=True)
