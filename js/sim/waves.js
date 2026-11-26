'use strict';
/* The shape of a night (data: CONFIG.shift.phases).
   Arrival WAVES that get harder, a BREAK after each one (no new cars; guests come out for theirs), then
   LAST CALL until the shift ends. Surviving to the end completes the shift; during a break after
   CONFIG.shift.clockOutFromWave waves you may clock out early instead.
   This module owns which phase we are in and everything derived from it: arrival pace + mix, patience,
   pickup cap, how fast guests finish inside, banners, the hotel's rush event and shift completion.
   The tutorial scripts its own pacing, so every helper returns the neutral value there. */
const PHASES = () => CONFIG.shift.phases;
function phaseStart(i) {
  let t = 0;
  for (let k = 0; k < i; k++) t += PHASES()[k].sec;
  return t;
}
const shiftLengthSec = () => phaseStart(PHASES().length);
const shiftEndHour = () => CONFIG.clock.startHour + shiftLengthSec() / CONFIG.clock.realSecPerGameHour;
function phaseIndexAt(t) {
  const P = PHASES();
  let acc = 0;
  for (let i = 0; i < P.length; i++) if (t < (acc += P[i].sec)) return i;
  return P.length - 1;
}
const curPhase = () => (S.tutorial ? null : PHASES()[phaseIndexAt(S.t)]);
// Random fun events roll only here: breaks and last call are for clearing the board (and skipping ahead).
const inWave = () => !!curPhase() && curPhase().kind === 'wave';
const phaseName = p => (p.event ? HOTEL.event.name : p.name);
const waveCount = () => PHASES().filter(p => p.kind === 'wave').length;
// 1-based number of the wave at or before phase i (a break reports the wave it follows).
const waveNumber = i =>
  PHASES()
    .slice(0, i + 1)
    .filter(p => p.kind === 'wave').length;
const phaseLeftSec = () => phaseStart(phaseIndexAt(S.t) + 1) - S.t;

const patienceMult = () => (curPhase() ? curPhase().patienceMult : 1);
const maxPickups = () => (curPhase() ? curPhase().maxPickups : Infinity);
const phaseTipMult = () => (curPhase() && curPhase().tipMult) || 1;
const phaseEventMult = () => (curPhase() && curPhase().eventMult) || 1;
// A time inside a wave: waveId's start + frac of its length (helicopter schedules).
function phaseTime(id, frac) {
  const i = PHASES().findIndex(p => p.id === id);
  return phaseStart(i) + frac * PHASES()[i].sec;
}
const stayRate = () => (curPhase() && curPhase().stayRate) || 1;
const pickupsAllowed = () => maxPickups() > 0;

// Seconds until the next arrival, or null when this phase has no arrivals (breaks, last call).
// Wave 1 is the learning wave and plays the same at every hotel; later waves use the hotel's pace.
function nextInterval() {
  const p = curPhase();
  if (bossSurge()) return rnd(...bossSurge().interval); // sim/boss.js: celebs and high rollers pour in
  if (!p || !p.interval) return null;
  const iv = rnd(...p.interval);
  return waveNumber(phaseIndexAt(S.t)) > 1 ? iv * HOTEL.arrivals.intervalMult : iv;
}
// Breaks and last call have no mix of their own: a forced spawn there (debug, scripted arrivals) uses wave 1's.
const arrivalMix = () => (bossSurge() && bossSurge().mix) || (curPhase() && curPhase().mix) || PHASES()[0].mix;

function canClockOut() {
  const p = curPhase();
  return S.phase === 'play' && !!p && p.kind === 'break' && S.stats.wavesCleared >= CONFIG.shift.clockOutFromWave;
}

/* ---- skipping ahead: NEXT WAVE (breaks) and END SHIFT (last call) ----
   A break can be cut short once nothing needs you outside: no guest at the curb, on the board or walking
   out, no queued job, no helicopter on approach and no fun event running. Guests still INSIDE stay inside,
   so their pickups land in the next wave: that is the risk, and the early-call bonus (CONFIG.shift.earlyCall)
   is the reward. Helper wages for the skipped time are charged (sim/crew.js chargeWages). */
function nothingOutside() {
  for (const g of S.guests.values()) if (g.state !== 'inside') return false;
  if (S.streetQueue.length || S.jobs.some(j => !j.aborted)) return false;
  if (S.heli && ['incoming', 'landed'].includes(S.heli.phase)) return false;
  return !activeEvent();
}
function canCallNextWave() {
  const p = curPhase();
  return (
    S.phase === 'play' &&
    !!p &&
    p.kind === 'break' &&
    phaseLeftSec() > CONFIG.shift.earlyCall.minSec &&
    nothingOutside()
  );
}
const earlyCallBonus = () => Math.round(Math.max(0, phaseLeftSec()) * CONFIG.shift.earlyCall.perSec);
function callNextWave() {
  if (!canCallNextWave()) return;
  const skipped = phaseLeftSec();
  const bonus = earlyCallBonus();
  S.t = phaseStart(phaseIndexAt(S.t) + 1);
  chargeWages(skipped);
  S.stats.earlyCalls++;
  S.stats.earlySec += Math.round(skipped);
  if (bonus > 0) earn(bonus, 'pay', { x: MAP.standX, y: MAP.standY - 10 });
  Sound.sfx('whistle');
  updateWaves(); // enter the wave now: banner, first arrival soon
}
// Last call is over once every guest has gone home; the rest of the clock is dead time.
function canEndShift() {
  const p = curPhase();
  return S.phase === 'play' && !!p && p.kind === 'last' && S.guests.size === 0 && nothingOutside();
}
function endShiftNow() {
  if (canEndShift()) completeShift();
}

/* ---- next-wave preview (shown in the message dock during breaks) ----
   Expected arrivals per tier for wave i, from its pace and mix and this hotel's crowd bias. These are
   averages, not a script: the real wave rolls its own dice. */
function wavePreview(i) {
  const p = PHASES()[i];
  if (!p || p.kind !== 'wave') return null;
  const mult = waveNumber(i) > 1 ? HOTEL.arrivals.intervalMult : 1;
  const n = p.sec / (((p.interval[0] + p.interval[1]) / 2) * mult);
  const mix = p.mix.map((w, k) => w * HOTEL.arrivals.mixMult[k]);
  const sum = mix.reduce((a, b) => a + b, 0) || 1;
  return {
    name: phaseName(p),
    cars: Math.round(n),
    event: !!p.event,
    boss: !!(p.event && S.boss && S.boss.stage === 'wait'),
    heli: !!(PAD && HOTEL.helo && HOTEL.helo.times.some(([id]) => id === p.id)),
    counts: TIERS.map((tier, k) => ({ tier, n: Math.round((n * mix[k]) / sum) })).filter(c => c.n > 0),
  };
}
const nextWavePreview = () => {
  const p = curPhase();
  return p && p.kind === 'break' ? wavePreview(phaseIndexAt(S.t) + 1) : null;
};

function updateWaves() {
  if (S.tutorial || S.phase !== 'play') return;
  if (S.t >= shiftLengthSec()) return completeShift();
  const i = phaseIndexAt(S.t);
  if (i !== S.phaseI) {
    const prev = PHASES()[S.phaseI];
    S.phaseI = i;
    enterPhase(PHASES()[i], prev);
  }
}
function enterPhase(p, prev) {
  if (prev && prev.kind === 'wave') S.stats.wavesCleared++;
  if (prev && prev.event) S.stats.eventsSurvived++;
  if (p.kind === 'wave') {
    const n = waveNumber(S.phaseI);
    S.banners.push({ text: t('banner.wave', { n, total: waveCount(), name: phaseName(p) }), sub: p.banner, t: 3 });
    if (p.event) Sound.sfx('gala');
    S.spawnT = Math.min(S.spawnT, rnd(1, 3));
  } else if (p.kind === 'break') {
    const sub = canClockOut() ? t('banner.clockOutOrStay') : p.banner;
    S.banners.push({ text: t('banner.break'), sub, t: 3 });
  } else {
    // last call: everyone still inside comes out within callOutSec
    for (const g of S.guests.values()) if (g.state === 'inside') g.stay = Math.min(g.stay, rnd(2, p.callOutSec));
    S.banners.push({ text: p.name, sub: p.banner, t: 3 });
  }
}
function completeShift() {
  if (S.phase !== 'play') return;
  if (S.rematch) return clockOut(); // a boss rematch is half a night: no full-shift bonuses or awards
  S.stats.wavesCleared = waveCount();
  S.shiftComplete = true;
  earn(CONFIG.shift.completeBonus, 'pay');
  beaterSweep();
  clockOut();
}
// Every beater that arrived tonight got parked: the casino adds a share of the whole night's earnings.
const sweptBeaters = () => S.stats.beatersIn > 0 && S.stats.beatersParked >= S.stats.beatersIn;
function beaterSweep() {
  if (!sweptBeaters()) return;
  const bonus = Math.round((S.stats.pay + S.stats.tips) * CONFIG.shift.beaterSweep.pct);
  S.stats.beaterSweep = 1;
  S.stats.beaterBonus = bonus;
  earn(bonus, 'pay');
}
