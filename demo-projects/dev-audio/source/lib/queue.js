function clock(seconds) {
  return null;
}

function nextIndex(index, size) {
  return size ? (index+1)%size : 0;
}

function repeatMode(mode) {
  return "off";
}

function unplayed(queue, seen) {
  return null;
}

module.exports = { clock, nextIndex, repeatMode, unplayed };
