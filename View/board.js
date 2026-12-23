import {BLACK, WHITE, counts} from "../Model/board.js";

const board = document.querySelector("#board");
const names = new Map([[BLACK, "Black"], [WHITE, "White"]]);
const cells = [];
const players = new Map();
const file = "ABCDEFGH";
const nameOf = i => file[i % 8] + (1 + (i >> 3));
let focus = 19;

for (const [side, color] of names) {
  const card = document.querySelector("#" + color.toLowerCase());
  players.set(side, {
    card, score: card.querySelector("strong"),
    type: card.querySelector("select"), depth: card.querySelector("input")
  });
}

export function human(side) {
  return players.get(side).type.value === "Human";
}

export function takeOver(side) {
  const player = players.get(side);
  player.type.value = "Human";
  player.depth.disabled = true;
}

export function depth(side) {
  const field = players.get(side).depth;
  return field.validity.valid ? field.valueAsNumber : null;
}

function focusSquare(i) {
  const previous = cells[focus];
  if (previous) previous.tabIndex = -1;
  focus = i;
  cells[i].tabIndex = 0;
}

export function connect({choose, undo, reset, configure}) {
  for (let i = 0; i < 64; i++) {
    const cell = document.createElement("button");
    cell.className = "square";
    cell.tabIndex = -1;
    cell.onclick = () => choose(i);
    cell.onfocus = () => focusSquare(i);
    cell.onkeydown = event => {
      const step = {ArrowUp:-8, ArrowDown:8, ArrowLeft:-1, ArrowRight:1}[event.key];
      if (!step) return;
      event.preventDefault();
      if (Math.abs(step) === 1 && ((i + step) >> 3) !== (i >> 3)) return;
      cells[i + step]?.focus();
    };
    cells.push(cell);
    board.append(cell);
  }
  for (const top of [25,75]) {
    for (const left of [25,75]) {
      const star = document.createElement("span");
      star.className = "star";
      star.style.top = top + "%";
      star.style.left = left + "%";
      board.append(star);
    }
  }

  for (const [side, {type, depth}] of players) {
    type.onchange = () => {
      depth.disabled = human(side);
      configure(side);
    };
    depth.onchange = () => {
      if (!depth.value) depth.value = depth.defaultValue;
      depth.reportValidity();
      configure(side);
    };
    depth.onkeydown = event => { if (event.key === "Enter") depth.blur(); };
  }
  document.querySelector("#new").onclick = reset;
  document.querySelector("#undo").onclick = undo;
}

export function draw({state, turn, canUndo, error, previous}) {
  const {position, last} = state;
  const {side, moves, passed} = turn;
  const {black, white} = counts(position);
  const done = !moves.length;
  const playable = human(side) && !done;
  board.style.setProperty("--ghost", side === BLACK ? "#16201e" : "#fff");
  for (const [color, {card, score}] of players) {
    card.classList.toggle("active", !done && color === side);
    score.textContent = color === BLACK ? black : white;
  }
  document.querySelector("#undo").disabled = !canUndo;
  const title = document.querySelector("#turn"), hint = document.querySelector("#hint");
  if (done) {
    title.textContent = black === white ? "Draw" : (black > white ? "Black" : "White") + " wins";
    hint.textContent = "Game over";
  } else {
    title.textContent = names.get(side) + " to move";
    const action = playable ? "" : "Iago is thinking…";
    hint.textContent = error || (passed ? names.get(-side) + " passes. " : "") + action;
  }
  if (!board.contains(document.activeElement)) focusSquare(moves[0] ?? 0);
  cells.forEach((cell,i) => {
    const disc = position[i], available = playable && moves.includes(i);
    cell.className = "square" + (available ? " legal" : "") + (last === i ? " last" : "");
    cell.setAttribute("aria-disabled", String(!available));
    const content = disc ? names.get(disc) : available ? "legal move" : "empty";
    cell.setAttribute("aria-label", nameOf(i) + ", " + content + (last === i ? ", last move" : ""));
    if (Number(cell.dataset.disc) === disc) return;
    cell.dataset.disc = disc;
    cell.replaceChildren();
    if (disc) {
      const piece = document.createElement("span");
      piece.className = "disc " + names.get(disc).toLowerCase();
      if (previous) piece.classList.add(previous[i] ? "flip" : "placed");
      cell.append(piece);
    }
  });
}
