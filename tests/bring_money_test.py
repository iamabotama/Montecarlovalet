"""Bring-money (career/bank.js, screens/shift_prep.js): take up to $500 of the bank into a shift as cash on hand.
It leaves the bank when the shift starts, buys helpers from minute one, never counts as earnings (score =
money - brought), and none of it comes back."""
import sys
from harness import Game, run

FAILS = []


def check(ok, what, info=''):
    print(('OK  ' if ok else 'FAIL') + ' ' + what, info)
    if not ok:
        FAILS.append(what)


BTN = "() => SCREENS.prep.buttons().find(b => /^Bring/.test(String(b.label)))"


async def main():
    async with Game() as g:
        await g.js("() => { SAVE.tutorialSeen = true; activeChar().xp = 250; UI.hotelSel = 'monte_carlo'; goScreen('prep'); }")
        check(await g.js('() => bringOptions()') == [0, 100, 200], 'options capped by a small bank ($250)')
        await g.js("() => { activeChar().xp = 2000; goScreen('prep'); }")
        check(await g.js('() => bringOptions()') == [0, 100, 200, 300, 400, 500], 'options capped at $500')
        labels = []
        for _ in range(7):
            labels.append(await g.js(f'() => {{ const b = ({BTN})(); const l = String(b.label); b.fn(); return l; }}'))
        check(labels == ['Bring cash: none', 'Bring $100 cash', 'Bring $200 cash', 'Bring $300 cash', 'Bring $400 cash', 'Bring $500 cash', 'Bring cash: none'],
              'prep button steps $0..$500 and wraps', labels)
        await g.shot('prep_bring')
        for _ in range(2):  # the wrap left it on $100
            await g.js(f'() => ({BTN})().fn()')  # -> $300
        await g.js("() => SCREENS.prep.buttons().find(b => String(b.label) === 'Start Shift').fn()")
        r = await g.js("() => ({ money: MCV.S.money, brought: MCV.S.brought, bank: activeChar().xp, saved: JSON.parse(localStorage.getItem(CONFIG.career.saveKey)).chars[0].xp })")
        check(r == {'money': 300, 'brought': 300, 'bank': 1700, 'saved': 1700}, '$300 leaves the bank (and the save) at shift start', r)
        await g.js('() => crewButton()')
        r = await g.js('() => ({ helpers: MCV.S.helpers.length, money: MCV.S.money })')
        check(r['helpers'] == 1 and r['money'] < 300, 'the cash hires a helper from minute one', r)
        # earn some, clock out at the end of the night: score and bank ignore the brought cash
        await g.js("() => { earn(800, 'pay'); completeShift(); }")
        for _ in range(40):
            await g.run(500)
            if await g.js('() => UI.screen !== "game"'):
                break
        while await g.js('UI.screen') == 'promotion':
            await g.tap(160, 166)
            await g.run(300)
        r = await g.js('() => ({ money: RESULT.money, brought: RESULT.brought, cash: MCV.S.money, earned: RESULT.st.pay + RESULT.st.tips, xp: RESULT.xp, bank: activeChar().xp })')
        check(r['money'] == r['cash'] - 300 and r['brought'] == 300, 'score = cash on hand - brought', r)
        check(r['bank'] == 1700 + r['xp'], 'unspent cash does not come back to the bank', r)
        await g.shot('bring_summary')
        check(await g.js("() => SCREENS.summary.render && true"), 'summary renders')
        # caps: a forged amount is clamped; an empty bank offers nothing
        await g.js("() => { activeChar().xp = 10000; startGame('monte_carlo', { bring: 99999 }); }")
        check(await g.js('() => MCV.S.brought') == 500 and await g.js('() => activeChar().xp') == 9500, 'bring is capped at $500')
        await g.js("() => { activeChar().xp = 0; goScreen('prep'); }")
        check(not await g.js(BTN), 'empty bank: no bring button')
        check(not g.errors, 'no page errors', g.errors[:3])
    print('FAILED' if FAILS else 'PASS')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    run(main())
