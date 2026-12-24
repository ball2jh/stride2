"""Make courses with water that comes while the player is on the way: down a slope
they climb, or across a plain they cross. Run from the repository root."""
import random

random.seed(4)
OUT = 'evaluation/challenges/changing'
WATER = 'shape water[level=0] - water=source pool'


def write(name, say, blocks, goal, sight, springs):
    lines = [f'# {say}', 'start 0 0 0', 'goal %d %d %d' % goal, WATER]
    # Runs along x keep the file short.
    for x, y, z in sorted(blocks, key=lambda b: (b[1], b[2], b[0])):
        if (x - 1, y, z) in blocks:
            continue
        end = x
        while (end + 1, y, z) in blocks:
            end += 1
        lines.append(f'stone {x} {y} {z}' if end == x else f'fill {x} {y} {z}  {end} {y} {z}')
    lines.append(f'sight {sight}')
    lines += ['later water[level=0] %d %d %d' % p for p in springs] + ['# best unknown', '']
    open(f'{OUT}/{name}.course', 'w').write('\n'.join(lines))


for n in range(1, 13):
    slope = n <= 6
    wide, long = random.randint(3, 5), random.randint(24, 36)
    steep = random.choice([2, 3, 4])
    top = {}
    for z in range(-2, long + 3):
        for x in range(-wide, wide + 1):
            top[x, z] = max(0, z - 3) // steep if slope else 0
    for _ in range(random.randint(8, 16)):
        x, z, up = random.randint(-wide, wide), random.randint(4, long - 3), random.choice([1, 1, 2, 3])
        top[x, z] += up
    goal = (0, top[0, long], long)
    blocks = {(x, y, z) for (x, z), h in top.items() for y in range(h - 1, h + 1)}
    if slope:
        # A low wall on both sides keeps the water on the slope.
        for z in range(-2, long + 3):
            h = max(0, z - 3) // steep
            blocks |= {(s * (wide + 1), y, z) for s in (-1, 1) for y in range(h - 1, h + 3)}
    blocks -= {(0, 0, 0), goal}
    springs = set()
    for _ in range(random.randint(1, 3) if slope else random.randint(4, 7)):
        x = random.randint(-wide + 1, wide - 1)
        z = random.randint(long - 7, long - 3) if slope else random.randint(6, long - 4)
        if (x, z) != (0, long):
            springs.add((x, top[x, z] + 1, z))
    say = 'Water comes down the slope.' if slope else 'Water spreads over the plain.'
    write(f'flood-{n}', say, blocks, goal, random.choice([12, 18, 1000]), sorted(springs))
