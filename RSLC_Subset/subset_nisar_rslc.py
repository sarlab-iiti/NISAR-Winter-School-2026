#!/usr/bin/env python3
"""Subset a NISAR RSLC HDF5 product to an area of interest.

All groups, datasets, attributes, links and dimension scales of the original
file are preserved; only the radar-grid arrays are cropped.
"""
import argparse
import math
import os
import sys

import numpy as np
import h5py
import pandas as pd
import geopandas as gpd
import isce3
from nisar.products.readers import RSLC

DIM_ATTRS = ("DIMENSION_LIST", "REFERENCE_LIST")

EPILOG = """
AOI input (give exactly one):
  --bbox MIN_LON MIN_LAT MAX_LON MAX_LAT   decimal degrees, WGS84, lon first
  --aoi  FILE                              .shp / .kml / .kmz / .geojson
                                           (non-WGS84 CRS is reprojected;
                                            shapefile without CRS = assumed 4326)

Examples:
  %(prog)s -i RSLC.h5 -o subset.h5 --bbox 75.80 22.60 75.95 22.75
  %(prog)s -i RSLC.h5 -o subset.h5 --aoi roi.kml --height 520
  %(prog)s -i RSLC.h5 -o subset.h5 --aoi roi.shp --dry-run
"""


# ---------------------------------------------------------------- AOI ----
def _enable_fiona_kml():
    try:
        import fiona
        for drv in ("KML", "LIBKML"):
            fiona.drvsupport.supported_drivers[drv] = "rw"
    except Exception:
        pass


def _list_layers(path):
    try:
        import pyogrio
        return [l[0] for l in pyogrio.list_layers(path)]
    except Exception:
        import fiona
        return fiona.listlayers(path)


def read_aoi_file(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"AOI file not found: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".kml", ".kmz"):
        _enable_fiona_kml()
        frames = []
        for layer in _list_layers(path):
            g = gpd.read_file(path, layer=layer)
            if len(g):
                frames.append(g)
        if not frames:
            raise ValueError(f"No features found in {path}")
        gdf = gpd.GeoDataFrame(pd.concat(frames, ignore_index=True),
                               geometry="geometry", crs=frames[0].crs)
    else:
        gdf = gpd.read_file(path)

    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
    if gdf.empty:
        raise ValueError(f"No valid geometries in {path}")
    if gdf.crs is None:
        print("WARNING: AOI has no CRS, assuming EPSG:4326")
        gdf = gdf.set_crs(epsg=4326)
    elif gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs(epsg=4326)
    return [float(v) for v in gdf.total_bounds]


def resolve_bbox(args):
    bbox = list(args.bbox) if args.bbox else read_aoi_file(args.aoi)
    min_lon, min_lat, max_lon, max_lat = bbox
    if not (-180 <= min_lon < max_lon <= 180 and -90 <= min_lat < max_lat <= 90):
        sys.exit(f"Invalid bbox {bbox}. Expected MIN_LON MIN_LAT MAX_LON MAX_LAT "
                 "with min < max (check lon/lat order).")
    print(f"AOI bbox (lon/lat): {bbox}")
    return bbox


# ------------------------------------------------------- radar geometry ----
def _epoch_offset(orbit, grid):
    try:
        return (orbit.reference_epoch - grid.ref_epoch).total_seconds()
    except Exception:
        return 0.0


def get_radar_bounds(rslc, freq, bbox, height, margin, npts=11):
    orbit = rslc.getOrbit()
    grid = rslc.getRadarGrid(freq)
    ellipsoid = isce3.core.WGS84_ELLIPSOID
    zero_doppler = isce3.core.LUT2d()
    off = _epoch_offset(orbit, grid)

    lons = np.linspace(bbox[0], bbox[2], npts)
    lats = np.linspace(bbox[1], bbox[3], npts)
    pts = ([[x, bbox[1], height] for x in lons] + [[x, bbox[3], height] for x in lons]
           + [[bbox[0], y, height] for y in lats] + [[bbox[2], y, height] for y in lats])

    az_idx, rg_idx, failed = [], [], 0
    for lon, lat, h in pts:
        xyz = ellipsoid.lon_lat_to_xyz([np.deg2rad(lon), np.deg2rad(lat), h])
        try:
            az_t, slant_r = isce3.geometry.geo2rdr_bracket(
                xyz=xyz, orbit=orbit, doppler=zero_doppler,
                wavelength=grid.wavelength, side=grid.lookside,
                tol_aztime=1e-7, time_start=orbit.start_time, time_end=orbit.end_time)
        except Exception:
            failed += 1
            continue
        az_idx.append((az_t + off - grid.sensing_start) * grid.prf)
        rg_idx.append((slant_r - grid.starting_range) / grid.range_pixel_spacing)

    if len(az_idx) < 4:
        raise RuntimeError(f"geo2rdr failed for {failed}/{len(pts)} points (freq {freq}).")

    az0 = max(0, math.floor(min(az_idx)) - margin)
    az1 = min(grid.length, math.ceil(max(az_idx)) + margin)
    rg0 = max(0, math.floor(min(rg_idx)) - margin)
    rg1 = min(grid.width, math.ceil(max(rg_idx)) + margin)

    if az1 <= az0 or rg1 <= rg0:
        raise ValueError(
            f"AOI does not overlap frequency {freq} grid: raw az=[{min(az_idx):.0f},"
            f"{max(az_idx):.0f}] vs [0,{grid.length}], rg=[{min(rg_idx):.0f},"
            f"{max(rg_idx):.0f}] vs [0,{grid.width}]")
    return az0, az1, rg0, rg1, grid.length, grid.width


# ------------------------------------------------------------- copying ----
def copy_attrs(src, dst):
    """Copy all attributes with original dtype/shape (except dimension-scale refs)."""
    for k in src.attrs.keys():
        if k in DIM_ATTRS:
            continue
        try:
            aid = src.attrs.get_id(k)
            dst.attrs.create(k, src.attrs[k], shape=aid.shape, dtype=aid.dtype)
        except Exception:
            try:
                dst.attrs[k] = src.attrs[k]
            except Exception as e:
                print(f"  WARNING: attribute '{k}' on {src.name} not copied: {e}")


def ds_props(obj, shape):
    """Storage properties of the source dataset, adapted to a new shape."""
    kw = {"dtype": obj.dtype}
    if obj.chunks:
        kw["chunks"] = tuple(max(1, min(c, s)) for c, s in zip(obj.chunks, shape))
        if obj.compression:
            kw["compression"] = obj.compression
            kw["compression_opts"] = obj.compression_opts
        kw["shuffle"] = obj.shuffle
        kw["fletcher32"] = obj.fletcher32
        if obj.scaleoffset is not None:
            kw["scaleoffset"] = obj.scaleoffset
    if obj.fillvalue is not None:
        kw["fillvalue"] = obj.fillvalue
    return kw


def copy_2d_blocks(src_ds, dst_ds, az_sl, rg_sl, rows=1024):
    n = az_sl.stop - az_sl.start
    for i in range(0, n, rows):
        a0 = az_sl.start + i
        a1 = min(az_sl.stop, a0 + rows)
        buf = np.empty((a1 - a0, rg_sl.stop - rg_sl.start), dtype=src_ds.dtype)
        src_ds.read_direct(buf, source_sel=(slice(a0, a1), rg_sl))
        dst_ds[i:i + (a1 - a0), :] = buf


def make_plan(full, obj, swaths, freqs, az_sl, slices, dims):
    if full == f"{swaths}/zeroDopplerTime":
        return ("1d", az_sl)
    for f in freqs:
        if not full.startswith(f"{swaths}/frequency{f}/"):
            continue
        a_sl, r_sl = slices[f]
        L, W = dims[f]
        if obj.ndim == 2 and obj.shape == (L, W):
            return ("2d", a_sl, r_sl)
        if obj.ndim == 1 and obj.shape[0] == W:
            return ("1d", r_sl)
        if obj.ndim == 1 and obj.shape[0] == L:
            return ("1d", a_sl)
        if obj.ndim == 2 and obj.shape[0] == L:
            return ("rows", a_sl, r_sl)
        return None
    return None


def write_subset(obj, parent, leaf, plan):
    if plan[0] == "1d":
        data = obj[plan[1]]
        new = parent.create_dataset(leaf, data=data, **ds_props(obj, data.shape))
    elif plan[0] == "rows":
        data = obj[plan[1], :]
        if leaf.startswith("validSamplesSubSwath"):
            r_sl = plan[2]
            data = (np.clip(data.astype(np.int64), r_sl.start, r_sl.stop)
                    - r_sl.start).astype(obj.dtype)
        new = parent.create_dataset(leaf, data=data, **ds_props(obj, data.shape))
    else:
        a_sl, r_sl = plan[1], plan[2]
        shape = (a_sl.stop - a_sl.start, r_sl.stop - r_sl.start)
        new = parent.create_dataset(leaf, shape=shape, **ds_props(obj, shape))
        copy_2d_blocks(obj, new, a_sl, r_sl)
    return new


def copy_tree(src_grp, dst_grp, ctx):
    """Recursively copy groups, datasets and links; crop radar-grid datasets."""
    for name in src_grp:
        link = src_grp.get(name, getlink=True)
        if isinstance(link, h5py.SoftLink):
            dst_grp[name] = h5py.SoftLink(link.path)
            continue
        if isinstance(link, h5py.ExternalLink):
            dst_grp[name] = h5py.ExternalLink(link.filename, link.path)
            continue

        obj = src_grp[name]
        if isinstance(obj, h5py.Group):
            new = dst_grp.require_group(name)
            copy_attrs(obj, new)
            copy_tree(obj, new, ctx)
            continue
        if not isinstance(obj, h5py.Dataset):  # committed datatype
            dst_grp[name] = obj
            continue

        addr = h5py.h5o.get_info(obj.id).addr
        if addr in ctx["seen"]:  # hard-linked duplicate
            dst_grp[name] = ctx["dst"][ctx["seen"][addr]]
            continue
        ctx["seen"][addr] = obj.name

        plan = make_plan(obj.name, obj, ctx["swaths"], ctx["freqs"],
                         ctx["az_sl"], ctx["slices"], ctx["dims"])
        if plan is None:
            src_grp.copy(obj, dst_grp, name=name)
            new = dst_grp[name]
            for k in DIM_ATTRS:  # references are rebuilt in a second pass
                if k in new.attrs:
                    del new.attrs[k]
        else:
            new = write_subset(obj, dst_grp, name, plan)
            copy_attrs(obj, new)
            ctx["cropped"][obj.name] = new.shape

        if "DIMENSION_LIST" in obj.attrs:
            ctx["dimlists"].append(obj.name)


def restore_dimension_scales(src, dst, dimlists):
    n_ok = n_fail = 0
    for path in dimlists:
        sds, dds = src[path], dst[path]
        dl = sds.attrs["DIMENSION_LIST"]
        for i, refs in enumerate(dl):
            for ref in refs:
                if not ref:
                    continue
                try:
                    scale_path = src[ref].name
                    dds.dims[i].attach_scale(dst[scale_path])
                    n_ok += 1
                except Exception as e:
                    n_fail += 1
                    print(f"  WARNING: scale link failed for {path} dim {i}: {e}")
    print(f"Dimension scales re-attached: {n_ok} ok, {n_fail} failed")


# --------------------------------------------------------- verification ----
def _inventory(h):
    groups, dsets = set(), {}

    def visit(name, obj):
        p = "/" + name
        if isinstance(obj, h5py.Group):
            groups.add(p)
        elif isinstance(obj, h5py.Dataset):
            dsets[p] = obj
    h.visititems(visit)
    return groups, dsets


def _attrs_equal(a, b):
    try:
        return np.array_equal(np.asarray(a), np.asarray(b))
    except Exception:
        return str(a) == str(b)


def verify(in_path, out_path, cropped):
    problems = 0
    with h5py.File(in_path, "r") as s, h5py.File(out_path, "r") as d:
        sg, sd = _inventory(s)
        dg, dd = _inventory(d)
        for label, a, b in (("group", sg, dg), ("dataset", set(sd), set(dd))):
            miss = sorted(a - b)
            if miss:
                problems += len(miss)
                print(f"  MISSING {label}s: {miss[:10]}{' ...' if len(miss) > 10 else ''}")
        print(f"Groups: {len(sg)} -> {len(dg)} | Datasets: {len(sd)} -> {len(dd)}")

        pairs = [("/", s, d)] + [(p, s[p], d[p]) for p in sg & dg] \
                + [(p, sd[p], dd[p]) for p in set(sd) & set(dd)]
        for p, so, do in pairs:
            for k in so.attrs:
                if k in DIM_ATTRS:
                    continue
                if k not in do.attrs:
                    problems += 1
                    print(f"  MISSING attr {p}@{k}")
                elif not _attrs_equal(so.attrs[k], do.attrs[k]):
                    problems += 1
                    print(f"  DIFFERENT attr {p}@{k}")
        for p in set(sd) & set(dd):
            if sd[p].dtype != dd[p].dtype:
                problems += 1
                print(f"  DTYPE changed: {p}")
            if sd[p].shape != dd[p].shape and p not in cropped:
                problems += 1
                print(f"  SHAPE changed (not intentionally cropped): {p}")
    print(f"Verification: {'PASSED' if problems == 0 else f'{problems} issue(s) found'}")
    print(f"Cropped datasets: {len(cropped)}")
    for p, shp in sorted(cropped.items()):
        print(f"  {p} -> {shp}")


# ----------------------------------------------------------------- main ----
def find_swaths_path(in_path):
    """Locate /science/<LSAR|SSAR>/RSLC/swaths in the file."""
    with h5py.File(in_path, "r") as h:
        for sar in h["science"]:
            p = f"/science/{sar}/RSLC/swaths"
            if p in h:
                return p
    raise KeyError("No /science/*/RSLC/swaths group found in input file")


def subset_nisar_rslc_h5(in_path, out_path, bbox, height, margin, dry_run, force):
    rslc = RSLC(hdf5file=in_path)
    swaths = find_swaths_path(in_path)
    print(f"Swaths group: {swaths}")
    freqs = list(rslc.frequencies)

    raw = {}
    for f in freqs:
        raw[f] = get_radar_bounds(rslc, f, bbox, height, margin)
        print(f"Frequency {f}: az [{raw[f][0]}:{raw[f][1]}] of {raw[f][4]}, "
              f"rg [{raw[f][2]}:{raw[f][3]}] of {raw[f][5]}")

    # zeroDopplerTime is shared by all frequencies -> use the union
    az_sl = slice(min(r[0] for r in raw.values()), max(r[1] for r in raw.values()))
    slices = {f: (az_sl, slice(raw[f][2], raw[f][3])) for f in freqs}
    dims = {f: (raw[f][4], raw[f][5]) for f in freqs}

    full_b = sub_b = 0
    with h5py.File(in_path, "r") as src:
        for f in freqs:
            L, W = dims[f]
            for ds in src[f"{swaths}/frequency{f}"].values():
                if isinstance(ds, h5py.Dataset) and ds.shape == (L, W):
                    full_b += ds.size * ds.dtype.itemsize
                    sub_b += ((az_sl.stop - az_sl.start)
                              * (slices[f][1].stop - slices[f][1].start) * ds.dtype.itemsize)
    frac = sub_b / full_b if full_b else 0
    print(f"Swath data: full {full_b/1e9:.2f} GB -> subset ~{sub_b/1e9:.3f} GB "
          f"({100*frac:.1f}% of frame, uncompressed)")

    if frac > 0.5 and not force:
        sys.exit("Subset covers >50% of the frame. Check AOI (lon/lat order, size) "
                 "or pass --force.")
    if dry_run:
        print("Dry run: nothing written.")
        return

    ctx = {"swaths": swaths, "freqs": freqs, "az_sl": az_sl, "slices": slices,
           "dims": dims, "seen": {}, "cropped": {}, "dimlists": []}
    with h5py.File(in_path, "r") as src, h5py.File(out_path, "w") as dst:
        ctx["dst"] = dst
        copy_attrs(src, dst)
        copy_tree(src, dst, ctx)
        restore_dimension_scales(src, dst, ctx["dimlists"])

    print(f"Wrote {out_path} ({os.path.getsize(out_path)/1e9:.3f} GB)")
    verify(in_path, out_path, ctx["cropped"])
    print("Note: metadata is preserved unchanged, so boundingPolygon, geolocation "
          "grids and radarGrid cubes still describe the full frame.")


def build_parser():
    p = argparse.ArgumentParser(
        description="Subset a NISAR RSLC .h5 product to a lon/lat bounding box, "
                    "shapefile, or KML. All groups, attributes and metadata are kept.",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-i", "--input", required=True, help="input NISAR RSLC .h5")
    p.add_argument("-o", "--output", required=True, help="output subset .h5")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--bbox", nargs=4, type=float,
                   metavar=("MIN_LON", "MIN_LAT", "MAX_LON", "MAX_LAT"),
                   help="bounding box in decimal degrees (WGS84)")
    g.add_argument("--aoi", metavar="FILE", help="AOI file: .shp, .kml, .kmz, .geojson")
    p.add_argument("--height", type=float, default=0.0,
                   help="mean terrain height in m above WGS84 ellipsoid (default 0)")
    p.add_argument("--margin", type=int, default=10,
                   help="extra pixels around the AOI footprint (default 10)")
    p.add_argument("--dry-run", action="store_true",
                   help="compute slices and estimated size, write nothing")
    p.add_argument("--force", action="store_true",
                   help="allow subsets larger than 50%% of the frame")
    return p


if __name__ == "__main__":
    a = build_parser().parse_args()
    if not os.path.exists(a.input):
        sys.exit(f"Input not found: {a.input}")
    if os.path.abspath(a.input) == os.path.abspath(a.output):
        sys.exit("Output must differ from input.")
    subset_nisar_rslc_h5(a.input, a.output, resolve_bbox(a), a.height,
                         a.margin, a.dry_run, a.force)
