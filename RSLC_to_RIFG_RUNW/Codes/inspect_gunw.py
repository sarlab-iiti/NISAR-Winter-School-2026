
import h5py

file = "/mnt/d/Tarun/NISAR_SCHOOL/output/GUNW__product.h5"

with h5py.File(file, "r") as f:

    print("\nGUNW DATASET STRUCTURE")
    print("=" * 70)

    def inspect(name, obj):
        if isinstance(obj, h5py.Dataset):
            if any(k in name.lower() for k in [
                "wrappedinterferogram",
                "unwrappedphase",
                "coherencemagnitude",
                "xcoordinates",
                "ycoordinates",
                "xcoordinate",
                "ycoordinate"
            ]):
                print(f"{name}")
                print(f"    Shape: {obj.shape}, dtype: {obj.dtype}")

    f.visititems(inspect)
