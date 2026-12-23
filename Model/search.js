import {legal, play, counts} from "./board.js";

//[Same table order and square orientations as patternspy]
const shapes = [
  [0,1,2,3,4,5,6,7], [8,9,10,11,12,13,14,15],
  [16,17,18,19,20,21,22,23], [24,25,26,27,28,29,30,31],
  [0,9,18,27,36,45,54,63], [1,10,19,28,37,46,55],
  [2,11,20,29,38,47], [3,12,21,30,39],
  [0,1,2,8,9,10,16,17,18], [0,1,2,3,8,9,10,11]
];
const rotate = i => 8 * (i % 8) + 7 - (i >> 3);
const reflect = i => 8 * (i % 8) + (i >> 3);
const patterns = [];
let mobility = 0;
for (const shape of shapes) {
  let original = shape, mirror = shape.map(reflect);
  for (let i = 0; i < 4; i++) {
    patterns.push({offset: mobility, cells: original}, {offset: mobility, cells: mirror});
    original = original.map(rotate);
    mirror = mirror.map(rotate);
  }
  mobility += 3 ** shape.length;
}

export function loadPlayer(buffer) {
  const length = (mobility + 65 + 65 + 129) * 3;
  if (buffer.byteLength !== 8 + length * 8) throw Error("Invalid player size");
  const view = new DataView(buffer);
  const games = Number(view.getBigUint64(0, true));
  const weights = new Float64Array(length);
  for (let i = 0; i < length; i++) weights[i] = view.getFloat64(8 + 8*i, true);
  if (!games || !weights.every(Number.isFinite)) throw Error("Invalid player data");
  return {games, weights};
}

function predict(board, side, holes, ours, weights) {
  const column = holes >= 30 ? 0 : 1;
  const progress = Math.max(0, Math.min(1, (52 - holes - 22 * column) / 22));
  let earlier = 0, later = 0;
  function add(row) {
    const start = 3 * row + column;
    earlier += weights[start];
    later += weights[start + 1];
  }
  for (const {offset, cells} of patterns) {
    let number = 0;
    for (let i = cells.length - 1; i >= 0; i--) {
      const disc = board[cells[i]];
      number = 3 * number + (disc === side ? 1 : disc ? 2 : 0);
    }
    add(offset + number);
  }
  const theirs = legal(board, -side).length;
  add(mobility + ours);
  add(mobility + 65 + theirs);
  add(mobility + 130 + 64 + ours - theirs);
  const score = earlier * (1 - progress) + later * progress;
  return Math.max(-64, Math.min(64, Number(score.toFixed(6))));
}

//[Iterative deepening with alpha-beta bounds, move hints and forced passes]
export function search(board, root, depth, weights) {
  const holes = counts(board).empty;
  const target = holes <= 8 ? holes : Math.min(holes, depth);
  const cache = new Map(), hints = new Map(), killers = new Map();
  let visits = 0;

  function visit(state, side, empty, left, alpha, beta, preferred) {
    visits++;
    const position = String.fromCharCode(side, ...state);
    const key = position + String.fromCharCode(left);
    const entry = cache.get(key);
    if (entry && (entry.bound === "exact" ||
      (entry.bound === "lower" && entry.score >= beta) ||
      (entry.bound === "upper" && entry.score <= alpha))) return entry;

    const moves = legal(state, side);
    if (!moves.length) {
      if (legal(state, -side).length) return visit(state, -side, empty, left, alpha, beta);
      const {black, white} = counts(state);
      const lead = root * (black - white);
      return {score: Math.sign(lead) * 12345 + lead};
    }
    if (!left) {
      const score = root * side * predict(state, side, empty, moves.length, weights);
      const leaf = {score, bound: "exact"};
      cache.set(key, leaf);
      return leaf;
    }

    const hint = preferred ?? hints.get(position);
    const killer = killers.get(left * side);
    const rank = move => move === hint ? 2 : move === killer ? 1 : 0;
    moves.sort((a, b) => rank(b) - rank(a));
    const low = alpha, high = beta, maximize = side === root;
    let score = maximize ? -Infinity : Infinity, move;
    for (const square of moves) {
      const next = play(state, side, square);
      const child = visit(next, -side, empty - 1, left - 1, alpha, beta);
      if (maximize ? child.score > score : child.score < score) {
        score = child.score;
        move = square;
      }
      if (maximize) alpha = Math.max(alpha, score);
      else beta = Math.min(beta, score);
      if (alpha >= beta) {
        killers.set(left * side, square);
        break;
      }
    }
    hints.set(position, move);
    const bound = score <= low ? "upper" : score >= high ? "lower" : "exact";
    const result = {move, score, bound};
    cache.set(key, result);
    return result;
  }

  let move = legal(board, root)[0], score;
  if (move === undefined) return {move: null, score: null, visits: 0, depth: 0};
  for (let d = 1; d <= target; d++) {
    ({move, score} = visit(board, root, holes, d, -Infinity, Infinity, move));
  }
  return {move, score, visits, depth: target};
}
