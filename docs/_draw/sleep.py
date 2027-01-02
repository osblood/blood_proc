"""The pictures of hproc_sleep_specs: python3 docs/_draw/sleep.py. The pieces are those of blood_finder, from the checkout beside this repo."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../../blood_finder/docs/_draw')); sys.dont_write_bytecode = True
from kit import Pic, wide
OUT = os.path.join(HERE, '../hproc_sleep_specs/svg')
FONT = "Inter, -apple-system, 'Segoe UI', 'DejaVu Sans', Helvetica, Arial, sans-serif"

def save(p, name):
    p_ = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {p.w} {p.h}" width="{p.w}" height="{p.h}" font-family="{FONT}" role="img" aria-label="{p.title}">' + f'<rect width="{p.w}" height="{p.h}" fill="{p.col("bg")}"/>' + ''.join(p.o) + '</svg>\n'
    open(f'{OUT}/{name}.svg', 'w').write(p_)

def card(p, x, y, w, h, icon, name, lines, c='ink', line='line', fill='card', dash=None):
    p.box(x, y, w, h, fill, 10, line, 1.4, dash=dash); p.icon(icon, x + 14, y + 13, 18, c); p.text(x + 40, y + 27, name, 14, 'ink', 600)
    for i, l in enumerate(lines): p.text(x + 14, y + 52 + i * 19, l, 12.5, 'mute')

def overview():
    p = Pic(960, 430, 'Who stays up, and who sleeps')
    p.text(40, 40, 'Who calls', 13, 'mute', 600)
    for i, (ic, t) in enumerate([('monitor', 'A window'), ('globe', 'A website'), ('server', 'Another Hero'), ('box', 'Another service')]):
        y = 58 + i * 84; p.box(40, y, 168, 60, 'card', 10, 'line'); p.icon(ic, 56, y + 21, 18, 'blue'); p.text(84, y + 35, t, 13.5, 'ink', 500)
    p.text(290, 40, 'Always up', 13, 'mute', 600)
    card(p, 290, 58, 220, 110, 'waypoints', 'hrouter', ['Everybody comes in', 'through it'], 'red', 'red')
    card(p, 290, 226, 220, 144, 'shield', 'hproc', ['Keeps all services. Holds', 'the door of who sleeps,', 'and wakes it on a call'], 'red', 'red')
    for i in range(3): p.path([(208, 88 + i * 84), (250, 88 + i * 84), (250, 113), (288, 113)], 'blue')
    p.path([(400, 168), (400, 224)], 'blue'); p.path([(208, 340), (288, 340)], 'blue')
    p.text(600, 40, 'The services', 13, 'mute', 600)
    for i, (n, s, up) in enumerate([('hdocs', 'asleep, 2 h', 0), ('hplanner', 'asleep, 40 min', 0), ('hpub', 'asleep, until 07:00', 0), ('hcode', 'in use', 1), ('hagent', 'busy: 1 task', 1)]):
        y = 58 + i * 64; p.box(600, y, 320, 50, 'card' if up else 'soft', 10, 'green' if up else 'faint', 1.3, dash=None if up else '5 4')
        p.icon('circle-play' if up else 'moon', 616, y + 16, 18, 'green' if up else 'purple'); p.text(646, y + 30, n, 14, 'ink' if up else 'mute', 600); p.text(904, y + 30, s, 12.5, 'green' if up else 'purple', at='end')
        p.path([(510, 298), (556, 298), (556, y + 25), (598, y + 25)], 'mute', 1.3, dash=None if up else '4 4')
    p.text(600, 404, 'Solid: it runs. Dashed: it does not run, and is there on a call.', 12.5, 'mute')
    save(p, 'overview')

def lanes(p, names, top, bottom, xs):
    for n, x, c in zip(names, xs, ('blue', 'red', 'green')):
        p.box(x - 80, top, 160, 34, 'card', 9, c, 1.5); p.text(x, top + 22, n, 13.5, 'ink', 600, 'middle'); p.line(x, top + 34, x, bottom, 'faint', 1.2, '4 4')

def msg(p, x1, x2, y, t, c='mute', sub=None, dash=None):
    p.path([(x1, y), (x2, y)], c, 1.7, dash=dash); m = (x1 + x2) / 2; w = wide(t, 12.5, 500) + 12
    p.box(m - w / 2, y - 24, w, 18, 'bg'); p.text(m, y - 10, t, 12.5, 'ink', 500, 'middle')
    if sub: p.text(m, y + 17, sub, 11.5, 'mute', at='middle')

def note(p, x, y, t, c='red', w=None, n=None):
    w = w or wide(t, 12.5) + 24; p.box(x - w / 2, y, w, 30, 'tint' if c == 'red' else c + '_t', 7, c, 1); p.text(x, y + 20, t, 12.5, 'ink', at='middle')
    if n: num(p, x - w / 2 - 16, y + 15, n)
def num(p, x, y, n):
    p.add(f'<circle cx="{x}" cy="{y}" r="10" fill="{p.col("ink")}"/>'); p.text(x, y + 4.2, str(n), 11.5, 'card', 600, 'middle')

def to_sleep():
    p = Pic(960, 600, 'From up to asleep'); A, B, C = 150, 480, 810
    lanes(p, ['Callers', 'hproc', 'The service'], 20, 580, (A, B, C))
    num(p, 30, 100, 1); msg(p, B, C, 100, 'May you sleep?', 'red'); msg(p, C, B, 142, 'Quiet for 5 minutes, nothing is open', 'green')
    note(p, B, 166, 'Keeps INFO and META, to answer for it', n='2')
    note(p, B, 222, 'Takes the door: one rename', n='3'); p.line(40, 272, 920, 272, 'red', 1.4, '7 5'); p.text(920, 290, 'From here on all who come are at hproc', 12, 'red', at='end')
    num(p, 30, 340, 4); msg(p, B, C, 340, 'And now? Did somebody come before me?', 'red', 'over the old socket'); msg(p, C, B, 392, 'No, nobody', 'green')
    note(p, B, 412, 'Writes down: it sleeps'); num(p, 30, 478, 5); msg(p, B, C, 478, 'Stop, please', 'red'); note(p, C, 494, 'Finishes, and ends with 0', 'green')
    msg(p, A, B, 540, 'A call in this moment', 'blue', 'waits at the door, and wakes it'); save(p, 'to_sleep')

def to_wake():
    p = Pic(960, 560, 'A call wakes the service'); A, B, C = 150, 480, 810
    lanes(p, ['Caller', 'hproc', 'The service'], 20, 540, (A, B, C)); p.box(C - 70, 66, 140, 124, 'bg'); p.icon('moon', C - 12, 84, 24, 'purple'); p.text(C, 130, 'does not run', 12.5, 'purple', at='middle')
    num(p, 30, 100, 3); msg(p, A, B, 100, 'Are you well?', 'mute'); msg(p, B, A, 138, 'Yes', 'mute', 'it sleeps on')
    num(p, 30, 196, 1); msg(p, A, B, 196, 'A call', 'blue'); note(p, B, 214, 'Looks at 5 bytes: it is a call', n='2')
    num(p, 30, 292, 4); msg(p, B, C, 292, 'Start, with the door and the callers', 'red', 'as open files')
    note(p, C, 326, 'Up after some milliseconds', 'green'); num(p, 30, 396, 5); msg(p, C, A, 396, 'The answer', 'green', 'straight to the caller: hproc is not in between')
    note(p, B, 436, 'Closes its own copies', n='6'); msg(p, A, C, 510, 'The next call goes straight to the service', 'blue'); save(p, 'to_wake')

def services():
    p = Pic(960, 440, 'The list of services with the column Sleep'); p.panel(24, 20, 912, 396); p.text(48, 54, 'Services', 17, 'ink', 600); p.chip(132, 40, '20', 'mute')
    p.box(700, 36, 212, 28, 'soft', 8); p.icon('search', 711, 43, 14); p.text(732, 55, 'Find a service', 12.5, 'faint')
    X = (48, 250, 360, 470, 800)
    for x, t in zip(X, ('Name', 'State', 'Memory', 'Sleep', 'Last used')): p.text(x, 92, t, 12, 'mute', 600)
    p.line(24, 104, 936, 104)
    rows = [('hproc', 1, '90 MB', 'core', 'mute', 'now'), ('hrouter', 1, '184 MB', 'core', 'mute', 'now'), ('hproxy', 1, '251 MB', 'always up: front door for the web', 'mute', 'now'), ('hcode', 1, '82 MB', 'in use', 'green', 'now'),
            ('hsal', 1, '115 MB', 'busy: 1 operation runs', 'amber', '12 min ago'), ('hplanner', 1, '24 MB', 'in 3 min', 'ink', '2 min ago'), ('hdocs', 0, '', 'asleep, 2 h', 'purple', '2 h ago'), ('hpub', 0, '', 'asleep, until 07:00', 'purple', '40 min ago')]
    for i, (n, up, m, s, c, l) in enumerate(rows):
        y = 104 + i * 38
        if i == 6: p.box(25, y, 910, 38, 'tint')
        if up: p.add(f'<circle cx="54" cy="{y + 19}" r="4.5" fill="{p.col("green")}"/>')
        else: p.icon('moon', 46, y + 11, 16, 'purple')
        p.text(74, y + 24, n, 13.5, 'ink', 500); p.text(X[1], y + 24, 'running' if up else 'asleep', 13, 'ink' if up else 'purple'); p.text(X[2], y + 24, m or '0', 13, 'ink' if up else 'mute'); p.text(X[3], y + 24, s, 13, c); p.text(X[4], y + 24, l, 13, 'mute')
        if i < 7: p.line(44, y + 38, 916, y + 38, 'soft')
    save(p, 'services')

def groups():
    p = Pic(960, 360, 'What each service needs before it can sleep')
    G = [('Always up', 'shield', 'red', ['hproc, hrouter', 'hproxy', 'hmycelium, its edge', 'and its supernode', 'hledger and its apps', 'hvideoconf', 'the Redis door']),
         ('Sleeps as it is', 'moon', 'purple', ['hlab', 'hdb', 'hindex', 'hcode', 'hdocs', 'hbiz']),
         ('When its work is done', 'hourglass', 'amber', ['hagent, haibroker', 'hembed, hpub, hsal', 'hboard, hplanner', 'hoffice, hfinder, hvoice', 'hfreeflow, hacp, hmusic', 'hvector, hcad, hphoto', 'hfilm, video director']),
         ('After a change', 'wrench', 'blue', ['hfoundry', 'hcommunicator', 'hreflex', 'hbuilder', 'hbuildmaster'])]
    for i, (t, ic, c, l) in enumerate(G):
        x = 24 + i * 230; p.box(x, 24, 220, 250, 'card', 12, c, 1.5); p.icon(ic, x + 16, 42, 18, c); p.text(x + 42, 56, t, 14, 'ink', 600)
        for k, n in enumerate(l): p.text(x + 16, 90 + k * 24, n, 13, 'mute')
    for i, (t, x, w) in enumerate([('Never sleeps', 24, 220), ('Step 4', 254, 450), ('Step 5', 714, 220)]):
        p.box(x, 296, w, 34, 'soft', 9); p.text(x + w / 2, 318, t, 13, 'ink', 500, 'middle')
    save(p, 'groups')

def tests():
    p = Pic(960, 330, 'Three kinds of containers')
    p.box(24, 24, 280, 276, 'card', 12, 'line', 1.5); p.text(42, 52, 'Small', 15, 'ink', 600); p.text(286, 52, 'a minute', 12.5, 'mute', at='end')
    p.box(324, 24, 280, 276, 'card', 12, 'line', 1.5); p.text(342, 52, 'Whole', 15, 'ink', 600); p.text(586, 52, 'some minutes', 12.5, 'mute', at='end')
    p.text(642, 52, 'Two Heroes', 15, 'ink', 600); p.box(624, 24, 312, 276, 'soft', 12, 'line', 1.5, dash='6 5'); p.text(642, 52, 'Two Heroes', 15, 'ink', 600)
    def app(x, y, w, t, c, d=None): p.box(x, y, w, 32, 'card', 7, c, 1.3, dash=d); p.text(x + w / 2, y + 21, t, 12.5, 'ink', 500, 'middle')
    app(42, 72, 244, 'hproc', 'red'); app(42, 112, 244, 'hrouter', 'red'); p.box(42, 156, 244, 76, 'amber_t', 7, 'amber', 1.3); p.text(54, 178, 'test service', 12.5, 'ink', 600); p.text(54, 198, 'starts slowly, hangs, crashes,', 12, 'mute'); p.text(54, 216, 'holds, asks for a time', 12, 'mute')
    p.text(42, 262, '1,000 callers', 12.5, 'blue'); p.text(42, 282, 'Nothing may be lost', 12.5, 'mute')
    app(342, 72, 118, 'hproc', 'red'); app(468, 72, 118, 'hrouter', 'red')
    for i, n in enumerate(['hdocs', 'hcode', 'hplanner', 'hpub', 'hfoundry', 'hagent', 'hdb', 'hsal', 'and all others']):
        app(342 + (i % 3) * 83, 116 + (i // 3) * 40, 78, n, 'purple', '4 3') if i < 8 else p.text(342 + 2 * 83 + 2, 217, 'all others', 12.5, 'mute')
    p.text(342, 262, 'With data in them', 12.5, 'blue'); p.text(342, 282, 'After 10 minutes: almost nothing', 12.5, 'mute')
    for k, x in enumerate((642, 800)):
        p.box(x, 72, 118, 160, 'card', 9, 'line', 1.3); p.text(x + 59, 96, f'Hero {k + 1}', 13, 'ink', 600, 'middle'); app(x + 10, 110, 98, 'hrouter', 'red'); app(x + 10, 150, 98, 'hproc', 'red'); app(x + 10, 190, 98, 'caller' if k == 0 else 'asleep', 'blue' if k == 0 else 'purple', None if k == 0 else '4 3')
    p.path([(750, 126), (808, 126)], 'blue'); p.text(642, 262, 'A call from far wakes', 12.5, 'blue'); p.text(642, 282, 'Without rights it wakes nobody', 12.5, 'mute'); save(p, 'tests')

for f in (overview, to_sleep, to_wake, services, groups, tests): f()
