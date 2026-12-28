import h5py

files = {
    "REFERENCE": "/mnt/d/Tarun/NISAR_TUTORIAL/data/reference/NISAR_L1_PR_RSLC_028_098_A_016_4005_DHDH_A_20260819T233918_20260819T233953_P05023_N_F_J_001.h5",

    "SECONDARY": "/mnt/d/Tarun/NISAR_TUTORIAL/data/secondary/NISAR_L1_PR_RSLC_029_098_A_016_4005_DHDH_A_20260831T233918_20260831T233952_P05023_N_F_J_001.h5"
}

for label, path in files.items():
    print("\n" + "=" * 65)
    print(label)
    print("=" * 65)

    with h5py.File(path, "r") as f:
        base = "/science/LSAR/RSLC/swaths"

        for freq in ["frequencyA", "frequencyB"]:
            group_path = f"{base}/{freq}"

            print(f"\n{freq}:")

            if group_path not in f:
                print("  Group not present")
                continue

            group = f[group_path]

            for name, obj in group.items():
                if isinstance(obj, h5py.Dataset):
                    print(f"  {name}: shape={obj.shape}, dtype={obj.dtype}")
                else:
                    print(f"  {name}/ [group]")

            pol_path = f"{group_path}/listOfPolarizations"
            if pol_path in f:
                print("  Polarizations:", f[pol_path][()])
