export const BLACK = 1, WHITE = -1;

export function opening() {
  const board = new Int8Array(64);
  board[27] = board[36] = WHITE;
  board[28] = board[35] = BLACK;
  return board;
}

//[Only lines with room for both an opponent and a friendly disc can flip]
const rays = Array.from({length: 64}, (_, square) => {
  const lines = [];
  for (const dr of [-1, 0, 1]) {
    for (const dc of [-1, 0, 1]) {
      if (!dr && !dc) continue;
      const line = [];
      let r = (square >> 3) + dr, c = (square % 8) + dc;
      while (r >= 0 && r < 8 && c >= 0 && c < 8) {
        line.push(8 * r + c);
        r += dr;
        c += dc;
      }
      if (line.length >= 2) lines.push(line);
    }
  }
  return lines;
});

function bracket(board, side, line) {
  let i = 0;
  while (board[line[i]] === -side) i++;
  return board[line[i]] === side ? i : 0;
}

export function legal(board, side) {
  const moves = [];
  for (let square = 0; square < 64; square++) {
    if (board[square]) continue;
    for (const line of rays[square]) {
      if (bracket(board, side, line)) {
        moves.push(square);
        break;
      }
    }
  }
  return moves;
}

export function play(board, side, square) {
  if (!rays[square] || board[square]) throw Error("Invalid square");
  const next = board.slice();
  for (const line of rays[square]) {
    const count = bracket(board, side, line);
    for (let i = 0; i < count; i++) next[line[i]] = side;
    if (count) next[square] = side;
  }
  if (!next[square]) throw Error("No discs bracketed");
  return next;
}

export function counts(board) {
  let black = 0, white = 0;
  for (const disc of board) {
    if (disc === BLACK) black++;
    if (disc === WHITE) white++;
  }
  return {black, white, empty: 64 - black - white};
}

export function turn(board, side) {
  const moves = legal(board, side);
  if (moves.length) return {side, moves, passed: false};
  return {side: -side, moves: legal(board, -side), passed: true};
}
