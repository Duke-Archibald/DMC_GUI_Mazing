import random


def bounded_step(y: int, x: int, up_prob: float = 0.5) -> int:
    """
    Randomly add +1 or -1 to y (with custom probabilities).

    Args:
        y: Current value (0 <= y <= x)
        x: Upper bound
        up_prob: Probability of +1 (0-1); rest is -1 prob
    """
    orig_y = y
    direction = random.choices(['up', 'down'], weights=[up_prob, 1 - up_prob], k=1)[0]
    print(direction)
    if direction == 'up':
        y += 1
        if y > x:
            y = orig_y - 1
    else:
        y -= 1
        if y < 0:
            y = orig_y + 1
    return y
maximum = 10
for x in range(maximum):
    print(bounded_step(10, maximum, .5))