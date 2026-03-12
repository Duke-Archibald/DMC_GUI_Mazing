import matplotlib.pyplot as plt
import numpy as np

# Get all registered colormap names (Matplotlib >= 3.6)
cmap_names = list(plt.colormaps())

# Or, for older Matplotlib:
# import matplotlib.cm as cm
# cmap_names = cm.cmap_d.keys()

# Positions from 0 to 1 (256 samples)
x = np.linspace(0, 1, 16)

for name in cmap_names:
    cmap = plt.get_cmap(name)
    # Get RGBA values in 0–1
    rgba = cmap(x)[:, :3]  # drop alpha
    # Scale to 0–255 and convert to int
    rgb_256 = (rgba * 255).astype(int)

    print(name)
    for r, g, b in rgb_256:
        print(f"({r},{g},{b}),")
    print()  # blank line between colormaps
