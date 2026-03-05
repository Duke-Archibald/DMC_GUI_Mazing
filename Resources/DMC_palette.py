import itertools
import os
import random
import re
from urllib import request

from matplotlib.colors import to_hex


def download_dmc_palette_gpl(url, filename="dmc_floss.gpl"):
    """Download the DMC .gpl palette file from the provided url if not exists."""
    if not os.path.isfile(filename):
        print(f"Downloading DMC palette from {url}...")
        request.urlretrieve(url, filename)
        print(f"Downloaded and saved as {filename}")
    else:
        print(f"{filename} already exists. Using local file.")
    return filename


def parse_gpl_palette(filename):
    a = 255.0
    listChar = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "a", "s", "d", "f",
                "g", "h", "j", "k", "l", "z", "x", "c", "v", "b", "n", "m"]
    combinations_of_length_r = list(itertools.combinations_with_replacement(listChar, 2))
    random.seed(42)
    """
    Parse a GIMP .gpl palette file.
    Returns a list of tuples: (DMC_code, color_name, (R, G, B))
    Where DMC_code is extracted from color name if in parentheses at the end, in format (DMC ###).
    """
    colors = {}
    with open(filename, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()
        # print(line)
        if not line or line.startswith("#") or line.startswith("GIMP Palette") or line.startswith(
                "Name:") or line.startswith("Columns:"):
            continue

        parts = line.split()
        if len(parts) < 3:
            continue

        try:
            r, g, b = map(float, parts[:3])
        except ValueError:
            continue

        full_name = " ".join(parts[3:]) if len(parts) > 3 else ""

        # Look for DMC code in parentheses at the end, e.g. (DMC 310) or (DMC A12B)
        dmc_code_match = re.search(r"\(DMC\s+([A-Za-z0-9]{1,5})\)$", full_name)
        if dmc_code_match:
            dmc_code = dmc_code_match.group(1)
            color_name = full_name[:dmc_code_match.start()].strip()
        else:
            dmc_code = ""
            color_name = full_name
        hex_A_DMC = to_hex((r / a, g / a, b / a, a / a), keep_alpha=True)
        hex_DMC = to_hex((r / a, g / a, b / a))
        # print(combinations_of_length_r)
        # print(len(combinations_of_length_r))
        Symbol = combinations_of_length_r.pop()
        colors[dmc_code] = {"Name": color_name,
                            "RGB_A": (int(r), int(g), int(b), int(a)),
                            "RGB": (int(r), int(g), int(b)),
                            "RGB_A_f": (r/a, g/a, b/a, a/a),
                            "RGB_f": (r/a, g/a, b/a),
                            "Hex_A": hex_A_DMC,
                            "Hex": hex_DMC,
                            "Symbol": str(Symbol[0])+str(Symbol[1])}

    return colors


def get_DMC_palette():
    dmc_palette_url = (
        "https://raw.githubusercontent.com/ksletmoe/dmc_floss_gimp_color_palette_generator/refs/heads/main/palettes/dmc_floss_2021-09-06.gpl")
    filename = download_dmc_palette_gpl(dmc_palette_url)
    return parse_gpl_palette(filename)
