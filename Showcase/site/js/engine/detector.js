const FAMILIES = 9;

/**
 * @typedef {object} Decision
 * @property {boolean} alarm
 * @property {number} score  attack probability, 1 - P(Benign)
 * @property {number} family  most probable attack family (1 to 8), also when there is no alarm
 * @property {boolean} sure  false means "attack, type unsure"
 */

/**
 * Turns nine probabilities into a decision.
 * @param {ArrayLike<number>} p  output of Model.score
 * @param {number} at  position of the flow's first probability: 9 * row
 * @param {number | null} level  alarm level; null is the normal setting (most probable family wins)
 * @param {number} sure  smallest share of the attack probability the named family must hold
 * @returns {Decision}
 */
export function decide(p, at, level, sure) {
  let family = 1;
  for (let c = 2; c < FAMILIES; c++) if (p[at + c] > p[at + family]) family = c;
  const top = p[at + family];
  const score = 1 - p[at];
  return {
    alarm: level === null || level === undefined ? top > p[at] : score > level,
    score,
    family,
    sure: score > 0 && top / score >= sure,
  };
}
