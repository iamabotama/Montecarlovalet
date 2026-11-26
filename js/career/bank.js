'use strict';
/* The bank: the character's ongoing score (today the same number as career XP, activeChar().xp).
   Bring-money: before a shift the player can take up to CONFIG.career.bring.max of it into the shift as
   cash on hand, for helpers, comps and the like. It leaves the bank when the shift starts (so closing the
   tab mid-shift can't keep it) and none of it comes back: what isn't spent is lost at shift end.
   Rank is not recalculated here; it settles at shift end with the rest of the career (progression.js). */
const bankBalance = (c = activeChar()) => Math.max(0, Math.floor(c.xp || 0));
// The amounts the prep screen offers: 0, step, 2*step ... up to the cap and what the bank holds.
function bringOptions() {
  const B = CONFIG.career.bring,
    top = Math.min(B.max, bankBalance());
  const out = [];
  for (let n = 0; n <= top; n += B.step) out.push(n);
  return out;
}
// Take n out of the bank for tonight's shift. Returns what was actually taken.
function takeIntoShift(n) {
  const amt = Math.max(0, Math.min(Math.floor(n || 0), CONFIG.career.bring.max, bankBalance()));
  if (!amt) return 0;
  activeChar().xp -= amt;
  writeSave();
  return amt;
}
