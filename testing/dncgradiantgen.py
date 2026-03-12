import json
from pprint import pprint


def mix(color0, color1, param=0.5, rnd=True):
    """Mix two color tuples evenly or with an optional weight parameter.

    Args:
        color0, color1 (tuple(float,float,float)): Color tuples in a same
            (arbitrary) space.
        param (float): A linear interpolation parameter 0 <= param <= 1
            used for mixing (default is 0.5).
        rnd (bool): Whether to round channel values, for RGB purposes
            (default is True).

    Returns:
        tuple(float,float,float): Mixed color.
    """
    if not (0 <= param <= 1):
        raise ValueError(f"interpolation parameter must be 0 <= param <= 1: {param}")
    if rnd:
        color_mixed = (
            round((1 - param) * color0[0] + param * color1[0]),
            round((1 - param) * color0[1] + param * color1[1]),
            round((1 - param) * color0[2] + param * color1[2]),
        )
    else:
        color_mixed = (
            (1 - param) * color0[0] + param * color1[0],
            (1 - param) * color0[1] + param * color1[1],
            (1 - param) * color0[2] + param * color1[2],
        )
    # color_mixed = tuple(((1-param) * ch0 + param * ch1) for ch0,ch1 in zip(color0,color1))
    # if rnd:
    # color_mixed = tuple(round(ch) for ch in color_mixed)
    return color_mixed

def rgb_to_dmc_key(rgb, DMC_colors1, base_dmc_codes):
    """Find DMC code for exact RGB match from base DMC colors."""
    for code, data in DMC_colors1.items():
        if tuple(data["RGB"]) == rgb:
            return code
    return None  # Should not happen for base colors



def generateNewGradiant(baseGradiant, peak, mixing, DMC_colors, ui):
    ordered_result = []
    pairs = [(i, mixing - i) for i in range(mixing + 1)]
    pairs.pop()

    # Map RGB → DMC
    base_dmc_map = {}
    for rgb in baseGradiant:
        for code, data in DMC_colors.items():
            if tuple(data["RGB"]) == rgb:
                base_dmc_map[tuple(rgb)] = code
                break

    # Build EXACT sequence you want
    n = len(baseGradiant)
    for x in range(n):
        rgb = baseGradiant[x]
        code = base_dmc_map[tuple(rgb)]

        # Base color first
        ordered_result.append((code, rgb))

        # Then mixes to next
        next_idx = (x + 1) % n
        rgb2 = baseGradiant[next_idx]
        code2 = base_dmc_map[tuple(rgb2)]

        for i, j in pairs:
            mixed_rgb = mix(rgb, rgb2, param=(i + 1) / (mixing + 1))
            mixed_key = f"{code}_{code2}"
            ordered_result.append((mixed_key, mixed_rgb))

    return ordered_result, pairs


def find_dmc_by_rgb(rgb_tuple, DMC_colors1):
    """Helper function to find closest DMC code by RGB (you may need to implement RGB distance logic)"""
    # Simple implementation - find DMC with exact RGB match or closest
    for code, data in DMC_colors1.items():
        if data["RGB"] == list(rgb_tuple):
            return code
    # If no exact match, you'd implement nearest neighbor search here
    # For now, return None or implement Euclidean distance search
    return "unknown"

with open("../Dictionaries/DMC_Colors.json", "r") as f:
    DMC_colors = json.load(f)
pprint(generateGradiant([(255, 214, 0), (5, 101, 23), (250, 50, 3), (0, 0, 0)], 30, 1, DMC_colors, None)[0])

