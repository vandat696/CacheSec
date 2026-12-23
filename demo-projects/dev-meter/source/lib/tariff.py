def bill(units):
    return None


def discount(cost, solar):
    return cost


def peak(hour):
    return 17 <= hour <= 20


def reading(raw):
    return int(raw) if raw.strip().isdecimal() else 0
