"""Taps on a crowded sidewalk (ui/input.js): a valet standing next to a waiting guest.
The crowd layout (render/crowd.js) steps them apart; a tap on each DRAWN sprite must reach that person,
not the neighbour whose padded 16x16 box also covers the spot."""
import sys
from harness import Game, run

FAILS = []


def check(ok, what, info=''):
    print(('OK  ' if ok else 'FAIL') + ' ' + what, info)
    if not ok:
        FAILS.append(what)


SETUP = '''() => { const S = MCV.S; S.money = 5000; crewButton();
  const w = S.helpers[0], g = spawnArrival('standard');
  g.state = 'pickWait'; g.x = 150; g.y = 34;
  w.job = null; w.walking = false; w.off = 0; w.x = g.x + 2; w.y = g.y + 8;  // drawn on top of the guest
  window._hits = []; const sw = selectWorker, tg = tapGuest;
  window.selectWorker = x => { _hits.push('valet'); return sw(x); };
  window.tapGuest = (x, s) => { _hits.push(x === g ? 'guest' : 'other'); return tg(x, s); };
  window._g = g; window._w = w; UI.paused = true; return !!w; }'''
SPOTS = '''() => { const g = _g, w = _w;
  const gx = g.x + crowdOff(g), wx = w.x + (w.off || 0) + crowdOff(w) - 2;
  return { guest: [gx + 2.5, g.y + 5], valet: [wx + 2.5, w.y - 8 + 5], go: crowdOff(g), wo: crowdOff(w) }; }'''
TAP = '''([x, y]) => { _hits = []; dispatch(hitTargets(), x, y); return _hits[0] || null; }'''


async def main():
    async with Game() as g:
        await g.start('monte_carlo')
        await g.js("() => { MCV.S.t = phaseTime('dinner', 0.1); }")
        check(await g.js(SETUP), 'helper hired, guest waiting beside him')
        await g.run(600)  # crowd layout steps them apart (drawn only; the sim is paused)
        p = await g.js(SPOTS)
        check(abs(p['wo'] - p['go']) >= 5, 'crowd layout moved them apart on screen', p)
        await g.shot('tap_crowd')
        check(await g.js(TAP, p['valet']) == 'valet', 'tap on the drawn valet selects the valet', p['valet'])
        check(await g.js(TAP, p['guest']) == 'guest', 'tap on the drawn guest reaches the guest', p['guest'])
        # sweep every pixel of each sprite, not just the centre
        bad = await g.js('''() => { const g = _g, w = _w, out = [];
          const gx = g.x + crowdOff(g), wx = w.x + (w.off || 0) + crowdOff(w) - 2;
          for (let dx = 0; dx < 5; dx++) for (let dy = 1; dy < 10; dy++) {
            _hits = []; dispatch(hitTargets(), gx + dx + 0.5, g.y + dy + 0.5); if (_hits[0] !== 'guest') out.push(['g', dx, dy, _hits[0]]);
            _hits = []; dispatch(hitTargets(), wx + dx + 0.5, w.y - 8 + dy + 0.5); if (_hits[0] !== 'valet') out.push(['v', dx, dy, _hits[0]]); }
          return out; }''')
        check(not bad, 'every pixel of each sprite reaches its owner', bad[:6])
        # padding still helps: a near miss beside a lone valet still selects him
        r = await g.js('''() => { _g.state = 'gone'; MCV.S.guests.delete(_g.id); _hits = [];
          const wx = _w.x + (_w.off || 0) + crowdOff(_w) - 2; dispatch(hitTargets(), wx - 3, _w.y - 3); return _hits[0] || null; }''')
        check(r == 'valet', 'near miss beside a lone valet still selects him', r)
        check(not g.errors, 'no page errors', g.errors[:3])
    print('FAILED' if FAILS else 'PASS')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    run(main())
