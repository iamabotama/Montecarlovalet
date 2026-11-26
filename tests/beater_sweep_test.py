"""Beater sweep (sim/waves.js beaterSweep, CONFIG.shift.beaterSweep): a completed night where every beater that
arrived got parked pays +30% of the night's earnings (pay + tips) and counts toward the 'Beater Sweep xN' badge.
Replaces the old flat every-car bonus. Also: an old save's Every Last Car award carries over as sweeps."""
import sys
from harness import Game, run

SAVE = {'version': 3, 'tutorialSeen': True}
FAILS = []


def check(name, ok, info=''):
    print('OK  ' if ok else 'FAIL', name, info)
    if not ok:
        FAILS.append(name)


async def shift(g, beaters, wave_off_one=False):
    """One night at Monte Carlo with random arrivals off: `beaters` beaters arrive, the bot parks them."""
    await g.js("goScreen('title')")
    await g.js("startGame('monte_carlo', { goals: [], loadout: [] })")
    await g.run(200)
    await g.js('() => { window.nextInterval = () => null; MCV.S.t = phaseTime("dinner", 0.1); }')  # only our cars arrive
    await g.bot()
    for i in range(beaters):
        await g.js("() => spawnArrival('beater')")
        await g.run(400)
    if wave_off_one:  # one more beater pulls up to the curb and is waved off (bot paused so it can't take it)
        await g.js("() => { clearInterval(window._bot); window._wo = spawnArrival('beater'); }")
        for _ in range(60):
            if await g.js("() => _wo.state === 'curbDrop'"):
                break
            await g.run(100)
        await g.js("() => waveOff(MCV.S.cars.get(_wo.carId), _wo)")
        await g.bot()
    for _ in range(120):
        st = await g.js('() => ({ in: MCV.S.stats.beatersIn, parked: MCV.S.stats.beatersParked })')
        if st['parked'] >= beaters:
            break
        await g.run(250)
    await g.js('() => { clearInterval(window._bot); MCV.DEBUG.scale = 1; MCV.S.stats.tips += 1000; MCV.S.stats.pay += 400; }')
    before = await g.js('() => MCV.S.stats.pay + MCV.S.stats.tips')
    await g.js('completeShift()')
    for _ in range(40):  # the summary appears after the clock-out animation
        await g.run(500)
        if await g.js('() => UI.screen !== "game"'):
            break
    while await g.js('UI.screen') == 'promotion':
        await g.tap(160, 166)
        await g.run(300)
    r = await g.js('''() => ({ sweep: RESULT.st.beaterSweep, bonus: RESULT.st.beaterBonus, in: RESULT.st.beatersIn,
        parked: RESULT.st.beatersParked, awards: RESULT.awards, count: activeChar().life.beaterSweep || 0,
        name: awardName(AWARDS.find(a => a.id === 'beaterSweep')), held: !!activeChar().awards.beaterSweep })''')
    r['before'] = before
    return r


async def main():
    async with Game(save=SAVE) as g:
        check('old flat bonus and award are gone', await g.js(
            "() => CONFIG.shift.everyCarBonus === undefined && !AWARDS.some(a => a.id === 'everyCar') && CONFIG.shift.beaterSweep.pct === 0.3"))
        r = await shift(g, beaters=2, wave_off_one=True)
        check('a beater waved off: no sweep, no bonus, no badge', r['sweep'] == 0 and r['bonus'] == 0 and r['in'] == 3 and not r['held'], r)
        r = await shift(g, beaters=0)
        check('no beaters arrived: no sweep (nothing to clear)', r['sweep'] == 0 and not r['held'], r)
        r = await shift(g, beaters=2)
        want = round((r['before'] + 150) * 0.3)  # 150 = the shift-complete bonus, paid first
        check('every beater parked: +30% of the whole night (pay + tips)', r['sweep'] == 1 and r['bonus'] == want, [r['bonus'], want])
        check('first sweep earns the badge', 'beaterSweep' in r['awards'] and r['count'] == 1 and r['name'] == 'Beater Sweep', r)
        await g.shot('beater_sweep_summary')
        r = await shift(g, beaters=1)
        check('second sweep: badge counts up, not awarded twice', r['sweep'] == 1 and 'beaterSweep' not in r['awards'] and r['name'] == 'Beater Sweep x2', r)
        check('no page errors', not g.errors, g.errors[:3])
    # an old save that earned Every Last Car on 3 nights
    old = {'version': 3, 'tutorialSeen': True, 'chars': [{'name': 'Old', 'xp': 0, 'awards': {'everyCar': '2026-10-01'}, 'life': {'everyCar': 3, 'marks': {}}}], 'activeChar': 0}
    async with Game(save=old) as g:
        r = await g.js('''() => ({ a: activeChar().awards, n: activeChar().life.beaterSweep,
            name: awardName(AWARDS.find(a => a.id === 'beaterSweep')) })''')
        check('old Every Last Car carries over as 3 sweeps', 'everyCar' not in r['a'] and r['a'].get('beaterSweep') == '2026-10-01' and r['n'] == 3 and r['name'] == 'Beater Sweep x3', r)
        check('no page errors (old save)', not g.errors, g.errors[:3])
    print('FAILED' if FAILS else 'PASS')
    sys.exit(1 if FAILS else 0)


run(main())
