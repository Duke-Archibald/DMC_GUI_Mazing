import random

from colortools import COLORMAPS as ct

gradiant1 = ct["viridis"]


def newInterpolate(gradiant, distanceValue, maxDistanceValue,up_prob: float = 0.5):
    # print("distance value",distanceValue)

    sectors = len(gradiant)
    delta = random.randint(0, 10)
    position = int((distanceValue / maxDistanceValue) // (1/sectors))
    position = position if position != sectors else 0
    seg_len = maxDistanceValue / len(gradiant)
    seg_distance_start = seg_len*position
    # direction = random.choices(['up', 'down'], weights=[up_prob, 1 - up_prob], k=1)[0]
    # if direction == "up":
    #     position = position+1
    # if direction == "down":
    #     position = position-1

    if seg_len * (position-1) < distanceValue-delta<seg_len*position:
        position = max(0, position - 1)
    elif seg_len * position < distanceValue+delta<seg_len*(position+1):
        position = min(len(gradiant)-1,position+1)
    return gradiant[position]

peak = 300
print("len gradiant",len(gradiant1))
distances = list(range(peak))


for x in range(peak):
    value = random.choice(distances)
    distances.remove(value)
    print(newInterpolate(gradiant1, value, peak))
# print(newInterpolate(gradiant1, value+10, peak))