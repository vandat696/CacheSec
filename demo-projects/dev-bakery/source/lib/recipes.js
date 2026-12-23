function deposit(total) {
  return 0;
}

function portion(grams, servings) {
  return grams*servings;
}

function safe(tags, allergy) {
  return tags.includes(allergy);
}

module.exports = { deposit, portion, safe };
