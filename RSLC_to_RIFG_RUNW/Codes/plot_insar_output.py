
# 1. Import libraries
import h5py
import numpy as np
import matplotlib.pyplot as plt

# 2. Input and output paths
base = "/mnt/d/Tarun/NISAR_SCHOOL/output"
file = base + "/GUNW__product.h5"
output = base + "/GUNW_geocoded_plot.png"

# 3. Read geocoded GUNW datasets
with h5py.File(file, "r") as f:

    root = "/science/LSAR/GUNW/grids/frequencyA"

    # Wrapped interferogram and coherence
    wrapped_group = root + "/wrappedInterferogram/HH"
    wrapped_complex = f[wrapped_group + "/wrappedInterferogram"][:]
    coherence = f[wrapped_group + "/coherenceMagnitude"][:]

    # Unwrapped interferometric phase
    unw_group = root + "/unwrappedInterferogram/HH"
    unwrapped = f[unw_group + "/unwrappedPhase"][:]

    # Geocoded coordinates
    x = f[wrapped_group + "/xCoordinates"][:]
    y = f[wrapped_group + "/yCoordinates"][:]

# 4. Calculate wrapped phase
wrapped = np.angle(wrapped_complex)

# 5. Print dataset information and statistics
for name, data in [
    ("Wrapped phase", wrapped),
    ("Coherence", coherence),
    ("Unwrapped phase", unwrapped)
]:
    valid = data[np.isfinite(data)]

    print("\n" + name)
    print("Shape:", data.shape)
    print("Minimum:", np.min(valid))
    print("Maximum:", np.max(valid))
    print("Mean:", np.mean(valid))
    print("Standard deviation:", np.std(valid))

print("\nGeocoded coordinates")
print("Easting:", x[0], "to", x[-1])
print("Northing:", y[0], "to", y[-1])
print("Pixel spacing:", x[1]-x[0], y[1]-y[0])

# 6. Define map extent and orientation
extent = [x.min(), x.max(), y.min(), y.max()]
origin = "upper" if y[0] > y[-1] else "lower"

# 7. Plot all three geocoded products
fig, axes = plt.subplots(1, 3, figsize=(19, 6))

plots = [
    (wrapped, "Wrapped Interferometric Phase", "twilight", "Phase (radians)", -np.pi, np.pi),
    (coherence, "Interferometric Coherence", "viridis", "Coherence", 0, 1),
    (unwrapped, "Unwrapped Interferometric Phase", "RdBu_r", "Phase (radians)", None, None)
]

for ax, (data, title, cmap, label, vmin, vmax) in zip(axes, plots):

    im = ax.imshow(
        data,
        cmap=cmap,
        origin=origin,
        extent=extent,
        vmin=vmin,
        vmax=vmax
    )

    ax.set_title(title)
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.set_aspect("equal")
    plt.colorbar(im, ax=ax, label=label)

fig.suptitle("NISAR Geocoded InSAR | Frequency A | HH")
plt.tight_layout()

# 8. Save and display
plt.savefig(output, dpi=300, bbox_inches="tight")
plt.show()

print("\nPlot saved:", output)
