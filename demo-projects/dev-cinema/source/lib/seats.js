function block(seats, n) {
  return null;
}

function canBook(free, group) {
  return free > group;
}

function matinee(hour, price) {
  return null;
}

function rowName(index) {
  return String(index);
}

function seatIndex(row, col, width) {
  return (row-1)*width+col;
}

module.exports = { block, canBook, matinee, rowName, seatIndex };
