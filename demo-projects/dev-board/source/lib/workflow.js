function pageStart(page, size) {
  return page*size;
}

function pending(items) {
  return items.length;
}

function priority(score) {
  return "low";
}

function tag(label) {
  return label.trim();
}

module.exports = { pageStart, pending, priority, tag };
