'use strict';
/* Money: earning pay/tips and the whale jackpot. */

function jackpot(g, tip) {
  const J = CONFIG.tips.jackpot;
  if (!isWhale(g.tier) || g.wait > J.maxWaitFrac * g.patience || Math.random() >= J.chance) return tip;
  S.banners.push({ text: t('banner.jackpot', { money: fmtMoney(J.amount) }), t: 2.5 });
  Sound.sfx('gala');
  S.shake = 0.2;
  return J.amount;
}
// Tonight's result: cash on hand minus what was brought from the bank (high score, stars, money goals).
const shiftScore = () => S.money - (S.brought || 0);
function earn(amt, kind, g) {
  S.money += amt;
  S.stats[kind === 'tip' ? 'tips' : 'pay'] += amt;
  if (kind === 'tip') {
    S.stats.biggestTip = Math.max(S.stats.biggestTip, amt);
    floater('+$' + amt, g.x + 2, g.y - 4, PAL.yellow);
    Sound.sfx(amt >= 40 ? 'bigcoin' : 'coin');
  }
}
// Hotel tip multiplier for ordinary tips (fixed amounts like the jackpot and VIP tip are not scaled).
const hotelTip = amt => Math.round(amt * HOTEL.mods.tipMult * phaseTipMult()); // hotel and wave (after party) bonus
