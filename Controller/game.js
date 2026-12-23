import {BLACK, opening, play, turn} from "../Model/board.js";
import * as view from "../View/board.js";

let state, current, worker, pending;
const history = [];

function cancel() {
  clearTimeout(pending);
  worker?.terminate();
  worker = null;
}

function reset() {
  cancel();
  history.length = 0;
  state = {position: opening(), next: BLACK, last: null};
  advance();
}

function choose(square) {
  if (view.human(current.side) && current.moves.includes(square)) place(square);
}

function place(square) {
  const previous = state.position;
  history.push(state);
  state = {position: play(previous, current.side, square), next: -current.side, last: square};
  advance(previous);
}

function undo() {
  if (!history.length) return;
  cancel();
  //[Rewind the reply as well so the human can choose a different move]
  const twoBots = !view.human(1) && !view.human(-1);
  do {
    state = history.pop();
    current = turn(state.position, state.next);
  } while (history.length && !twoBots && !view.human(current.side));
  if (twoBots) {
    view.takeOver(current.side);
  }
  advance();
}

function configure(side) {
  if (side !== current.side || !current.moves.length) return;
  cancel();
  advance();
}

function render(error, previous) {
  view.draw({state, turn: current, canUndo: history.length > 0, error, previous});
}

function failure() {
  cancel();
  render("Iago couldn't load. Try New game or select Human.");
}

function advance(previous) {
  current = turn(state.position, state.next);
  render(null, previous);
  const {side, moves} = current;
  if (!moves.length || view.human(side)) return;
  const depth = view.depth(side);
  if (!depth) return render("Enter a depth from 1 to 60 for Iago.");

  //[Discard replies from searches cancelled by a reset or player change]
  const started = performance.now();
  try {
    worker ??= new Worker(new URL("./worker.js", import.meta.url), {type:"module"});
    const active = worker;
    active.onerror = () => { if (worker === active) failure(); };
    active.onmessage = ({data}) => {
      if (worker !== active) return;
      if (data.error || !moves.includes(data.move)) return failure();
      pending = setTimeout(() => place(data.move), Math.max(0, 450 - (performance.now() - started)));
    };
    active.postMessage({board: state.position, side, depth});
  } catch {
    failure();
  }
}

view.connect({choose, undo, reset, configure});
reset();
