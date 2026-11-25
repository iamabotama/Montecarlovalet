"""Hidden debug switch (js/core/debug_switch.js + 404.html): normal players never see the DEBUG button.
/debug (or ?debug=1) turns it on for this device and is remembered; /nodebug (or ?nodebug=1) turns it off.
The /debug path is checked for real through a tiny server that serves 404.html for unknown paths, like GitHub Pages."""
import sys, threading, functools, os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from harness import Game, run, URL, ROOT

FAILS = []


def check(ok, what, info=''):
    print(('OK  ' if ok else 'FAIL') + ' ' + what, info)
    if not ok:
        FAILS.append(what)


HAS_BTN = "() => SCREENS.title.buttons().some(b => b.label === 'DEBUG')"


class Pages(SimpleHTTPRequestHandler):  # unknown path -> 404.html with a 404 status, as GitHub Pages does
    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = open(os.path.join(ROOT, '404.html'), 'rb').read()
        self.send_response(404)
        self.send_header('Content-Type', 'text/html')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


async def title(g, url):
    await g.page.goto(url)
    await g.page.wait_for_function('() => !!window.MCV', timeout=10000)
    await g.js("() => { SAVE.tutorialSeen = true; goScreen('title'); }")


async def main():
    async with Game() as g:
        # parser
        r = await g.js('''() => ['/debug', '/debug/', '/Debug', '/nodebug', '/a/b/debug', '/', '/debugger', ''].map(debugSwitchFromPath)''')
        check(r == ['on', 'on', 'on', 'off', 'on', None, None, None], 'path parser', r)
        r = await g.js('''() => ['?debug=1', '?x=2&debug=1', '?nodebug=1', '?nodebug', '?debug=0', '?debug=10', ''].map(debugSwitchFromQuery)''')
        check(r == ['on', 'on', 'off', 'off', 'off', None, None], 'query parser', r)
        # default: hidden
        check(not await g.js('() => CONFIG.debugMenu'), 'CONFIG.debugMenu is off')
        await g.js("() => { SAVE.tutorialSeen = true; goScreen('title'); }")
        check(not await g.js(HAS_BTN), 'normal player: no DEBUG button')
        # ?debug=1 turns it on, and it is remembered without the parameter
        await title(g, URL + '?debug=1')
        check(await g.js(HAS_BTN), '?debug=1 shows the DEBUG button')
        await title(g, URL)
        check(await g.js(HAS_BTN), 'remembered on this device after reload')
        await g.js("() => SCREENS.title.buttons().find(b => b.label === 'DEBUG').fn()")
        check(await g.js('() => UI.screen') == 'debugMenu', 'DEBUG opens the menu')
        await g.js("() => SCREENS.debugMenu.buttons().find(b => String(b.label).startsWith('Quit debug')).fn()")
        check(await g.js('() => UI.screen') == 'title', 'Quit debug closes it')
        # ?nodebug=1 clears it
        await title(g, URL + '?nodebug=1')
        check(not await g.js(HAS_BTN), '?nodebug=1 hides it')
        await title(g, URL)
        check(not await g.js(HAS_BTN), 'stays hidden after reload')
        check(not g.errors, 'no page errors (file)', g.errors[:3])

        # the real paths, through 404.html
        srv = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Pages, directory=ROOT))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{srv.server_port}'
        try:
            await title(g, base + '/')
            check(not await g.js(HAS_BTN), 'http: hidden by default')
            await g.page.goto(base + '/debug')
            await g.page.wait_for_url(base + '/', timeout=5000)
            await g.page.wait_for_function('() => !!window.MCV', timeout=10000)
            await g.js("() => { SAVE.tutorialSeen = true; goScreen('title'); }")
            check(await g.js(HAS_BTN), '/debug -> back to the game with the DEBUG button')
            await g.page.goto(base + '/nodebug/')
            await g.page.wait_for_url(base + '/', timeout=5000)
            await g.page.wait_for_function('() => !!window.MCV', timeout=10000)
            await g.js("() => { SAVE.tutorialSeen = true; goScreen('title'); }")
            check(not await g.js(HAS_BTN), '/nodebug/ -> back to the game, button gone')
            await g.page.goto(base + '/some/old/link')
            await g.page.wait_for_url(base + '/', timeout=5000)
            check(True, 'any other unknown path goes home')
        finally:
            srv.shutdown()
        errs = [e for e in g.errors if 'status of 404' not in e]  # /debug etc. answer 404 on purpose, like Pages
        check(not errs, 'no page errors', errs[:3])
    print('FAILED' if FAILS else 'PASS')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    run(main())
