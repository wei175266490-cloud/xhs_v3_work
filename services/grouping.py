import random
from dataclasses import dataclass
from typing import List, Sequence, Tuple


@dataclass
class GroupingResult:
    groups: List[List[str]]
    group_size: int


def auto_group(names: Sequence[str], group_count: int, seed: int | None = None) -> GroupingResult:
    """Auto split into N groups. Make each group size equal to ceil(len(names)/N).
    If not enough items, randomly duplicate existing items to fill.
    """
    if group_count <= 0:
        raise ValueError("group_count must be > 0")
    rnd = random.Random(seed)
    items = list(names)
    rnd.shuffle(items)
    total = len(items)
    if total == 0:
        return GroupingResult(groups=[[] for _ in range(group_count)], group_size=0)
    group_size = (total + group_count - 1) // group_count  # ceil
    groups: List[List[str]] = [[] for _ in range(group_count)]
    idx = 0
    for g in range(group_count):
        for _ in range(group_size):
            if idx < total:
                groups[g].append(items[idx])
                idx += 1
            else:
                # duplicate randomly
                groups[g].append(rnd.choice(items))
    return GroupingResult(groups=groups, group_size=group_size)


def insert_into_all_groups(
    groups: List[List[str]],
    insert_names: Sequence[str],
    per_group: int | str,  # int or 'random'
    order: str,  # 'random' or 'position'
    position: int = 1,
    seed: int | None = None,
) -> List[List[str]]:
    """Insert images into every group.

    per_group:
      - int: fixed amount
      - 'random': 1..len(insert_names)

    order:
      - 'random': random positions
      - 'position': insert at 1-based index `position` (clamped)
    """
    rnd = random.Random(seed)
    if not insert_names:
        return groups
    out: List[List[str]] = []
    for g in groups:
        g2 = list(g)
        if per_group == 'random':
            k = rnd.randint(1, max(1, len(insert_names)))
        else:
            k = max(0, int(per_group))
        picks = [rnd.choice(list(insert_names)) for _ in range(k)]
        if order == 'random':
            for p in picks:
                pos = rnd.randint(0, len(g2))
                g2.insert(pos, p)
        else:
            # position is based on first group size notion; clamp
            pos0 = max(0, int(position) - 1)
            pos0 = min(pos0, len(g2))
            for i, p in enumerate(picks):
                g2.insert(min(pos0 + i, len(g2)), p)
        out.append(g2)
    return out
