# 1. Import libraries
import h5py
import numpy as np
import matplotlib.pyplot as plt
import os

# 2. Define input files
files = {
    "REFERENCE": "/mnt/d/Tarun/NISAR_TUTORIAL_NEPAL/data/reference/NISAR_L1_PR_RSLC_028_098_A_016_4005_DHDH_A_20260819T233918_20260819T233953_P05023_N_F_J_001_subset_az11145-15764_rg16047-21503.h5",
    "SECONDARY": "/mnt/d/Tarun/NISAR_TUTORIAL_NEPAL/data/secondary/NISAR_L1_PR_RSLC_029_098_A_016_4005_DHDH_A_20260831T233918_20260831T233952_P05023_N_F_J_001_subset_az10862-15387_rg16047-21503.h5"
}

frequency = "A"
polarization = "HH"

output_dir = "/mnt/d/Tarun/NISAR_TUTORIAL_NEPAL/output"
os.makedirs(output_dir, exist_ok=True)

slc_data = {}

# 3. Read metadata and extract SLC data
for label, filepath in files.items():

    print("\n" + "=" * 60)
    print(label)
    print("=" * 60)

    with h5py.File(filepath, "r") as f:

        # Print acquisition metadata
        group = f["/science/LSAR/identification"]

        for key in group.keys():
            value = group[key][()]

            if isinstance(value, bytes):
                value = value.decode()

            print(f"{key}: {value}")

        # Read complex SLC
        slc_path = f"/science/LSAR/RSLC/swaths/frequency{frequency}/{polarization}"
        slc = f[slc_path][:]

        slc_data[label] = slc

        # Print SLC information
        amplitude = np.abs(slc)
        phase = np.angle(slc)

        print("\nSLC information")
        print("Shape:", slc.shape)
        print("Data type:", slc.dtype)

        print("\nAmplitude information")
        print("Minimum:", np.min(amplitude))
        print("Maximum:", np.max(amplitude))
        print("Mean:", np.mean(amplitude))

        print("\nPhase information (radians)")
        print("Minimum:", np.min(phase))
        print("Maximum:", np.max(phase))
        print("Mean:", np.mean(phase))

# 4. Calculate amplitude in decibels
ref_amp = 20 * np.log10(np.abs(slc_data["REFERENCE"]) + 1e-10)
sec_amp = 20 * np.log10(np.abs(slc_data["SECONDARY"]) + 1e-10)

# 5. Plot reference and secondary amplitude
fig, axes = plt.subplots(1, 2, figsize=(15, 7))

plots = [
    (ref_amp, "Reference SLC - 19 August 2026"),
    (sec_amp, "Secondary SLC - 31 August 2026")
]

for ax, (data, title) in zip(axes, plots):
    im = ax.imshow(data, cmap="gray", origin="upper")
    ax.set_title(title)
    ax.set_xlabel("Range pixels")
    ax.set_ylabel("Azimuth pixels")
    plt.colorbar(im, ax=ax, label="Amplitude (dB)")

fig.suptitle(f"NISAR L-band RSLC | Frequency {frequency} | {polarization}")
plt.tight_layout()

# 6. Save and display figure
output_file = output_dir + "/Reference_Secondary_SLC.png"

plt.savefig(output_file, dpi=300, bbox_inches="tight")
plt.show()

print("\nSLC extraction and visualization completed.")
print("Output saved at:", output_file)
