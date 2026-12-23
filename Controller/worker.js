import {loadPlayer, search} from "../Model/search.js";

let player;
self.onmessage = async ({data}) => {
  try {
    if (!player) {
      const response = await fetch(new URL("../player.bin", import.meta.url));
      if (!response.ok) throw Error("Missing player.bin");
      player = loadPlayer(await response.arrayBuffer());
    }
    const {board, side, depth} = data;
    const result = search(board, side, depth, player.weights);
    self.postMessage({move: result.move, games: player.games});
  } catch (error) {
    self.postMessage({error: error.message});
  }
};
