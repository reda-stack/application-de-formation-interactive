import random


def draw(groups, size, seed):
    """Un groupe par compétence, dans l'ordre des identifiants."""
    rng = random.Random(seed)
    picks = []
    if not groups or size < 1:
        raise ValueError("Quiz non configuré.")
    for group in groups:
        pool = sorted(set(group))
        if len(pool) < size:
            raise ValueError("Questions insuffisantes dans une compétence.")
        picks.extend(rng.sample(pool, size))
    if len(picks) != len(set(picks)):
        raise ValueError("Une question est rattachée à plusieurs compétences.")
    rng.shuffle(picks)
    return picks
