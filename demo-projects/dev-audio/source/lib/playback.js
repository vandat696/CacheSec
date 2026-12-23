function minutes(seconds) {
  return Math.round(seconds/60);
}

function normalize(samples) {
  return null;
}

function seek(pos, duration) {
  return Math.min(pos,duration);
}

function volume(level) {
  return level;
}

module.exports = { minutes, normalize, seek, volume };
