# 1. Import libraries
import rasterio
import numpy as np
import matplotlib.pyplot as plt
import os

# 2. Define DEM path
dem_path = "/mnt/d/Tarun/NISAR_SCHOOL/dem/langtang_dem_ellipsoid.tif"

output_dir = "/mnt/d/Tarun/NISAR_TUTORIAL_NEPAL/output"
os.makedirs(output_dir, exist_ok=True)

# 3. Read DEM and print metadata
with rasterio.open(dem_path) as src:

    dem = src.read(1)
    valid = dem[src.read_masks(1) > 0]

    print("\n" + "=" * 60)
    print("DEM INFORMATION")
    print("=" * 60)

    print("File:", os.path.basename(dem_path))
    print("Width:", src.width)
    print("Height:", src.height)
    print("Number of bands:", src.count)
    print("Data type:", src.dtypes[0])
    print("CRS:", src.crs)
    print("Resolution:", src.res)
    print("Bounds:", src.bounds)
    print("NoData value:", src.nodata)

    print("\nElevation Information")
    print("Minimum:", np.min(valid), "m")
    print("Maximum:", np.max(valid), "m")
    print("Mean:", np.mean(valid), "m")
    print("Standard deviation:", np.std(valid), "m")

# 4. Prepare DEM for visualization
dem = dem.astype(float)
if src.nodata is not None:
    dem[dem == src.nodata] = np.nan

# 5. Plot DEM
plt.figure(figsize=(10, 8))

im = plt.imshow(dem, cmap="terrain", origin="upper")
plt.colorbar(im, label="Elevation (m)")

plt.title("Langtang DEM")
plt.xlabel("Column (pixels)")
plt.ylabel("Row (pixels)")
plt.tight_layout()

# 6. Save and display figure
output_file = output_dir + "/Langtang_DEM.png"

plt.savefig(output_file, dpi=300, bbox_inches="tight")
plt.show()

print("\nDEM inspection completed.")
print("Figure saved at:", output_file)
