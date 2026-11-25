'use strict';
/* Hidden debug switch (a switch, not a lock). Normal players never see the DEBUG button.
   Turn it on for this device:  montecarlovalet.com/debug    (or ?debug=1)
   Turn it off again:           montecarlovalet.com/nodebug  (or ?nodebug=1 / ?debug=0)
   The choice is remembered per device in localStorage. GitHub Pages serves /debug and /nodebug through
   404.html, which loads this same file, applies the path and sends the player back to the game.
   Knows nothing about the game: one storage key, no CONFIG (it loads before data/). */
const DEBUG_SWITCH_KEY = 'mcvalet.debug';

// 'on' | 'off' | null for a URL path ('/debug', '/nodebug/', '/Debug'...).
function debugSwitchFromPath(path) {
  const last = String(path || '')
    .replace(/\/+$/, '')
    .split('/')
    .pop()
    .toLowerCase();
  return last === 'debug' ? 'on' : last === 'nodebug' ? 'off' : null;
}
// 'on' | 'off' | null for a query string ('?debug=1', '?nodebug=1', '?debug=0').
function debugSwitchFromQuery(search) {
  const q = String(search || '');
  if (/[?&]nodebug(=|&|$)/.test(q) || /[?&]debug=0(&|$)/.test(q)) return 'off';
  if (/[?&]debug=1(&|$)/.test(q)) return 'on';
  return null;
}
function setDebugSwitch(v) {
  try {
    if (v === 'on') localStorage.setItem(DEBUG_SWITCH_KEY, '1');
    else if (v === 'off') localStorage.removeItem(DEBUG_SWITCH_KEY);
  } catch (e) {
    /* private mode / storage blocked: the switch simply stays off */
  }
}
function debugSwitchOn() {
  try {
    return localStorage.getItem(DEBUG_SWITCH_KEY) === '1';
  } catch (e) {
    return false;
  }
}
// In the game page: apply ?debug=1 / ?nodebug=1 once at load.
if (typeof location !== 'undefined') setDebugSwitch(debugSwitchFromQuery(location.search));
