# NISAR L-Band D-InSAR Processing over Langtang, Nepal using ISCE3

## Overview

This repository provides a practical tutorial on processing NISAR L-band Repeat-pass Single Look Complex (RSLC) data using ISCE3.

The tutorial demonstrates the generation of interferometric products over the Langtang region of Nepal using two NISAR acquisitions. It covers RSLC data and DEM inspection, interferometric processing, and visualization of the resulting products.

This tutorial was presented at the IEEE GRSS NISAR Winter School 2026, held at IIT Indore, India.

## Study Area and NISAR Data

The study area is the Langtang region of Nepal, selected in the context of the disaster event.

Two NISAR L-band RSLC acquisitions were used:

| Parameter | Reference | Secondary |
|---|---|---|
| Acquisition Date | 19 August 2026 | 31 August 2026 |
| Track Number | 98 | 98 |
| Orbit Direction | Ascending | Ascending |
| Frequency | A | A |
| Polarization | HH | HH |

The temporal baseline between the two acquisitions is 12 days.

The original RSLC scenes were spatially subsetted over the Langtang region to reduce the data volume and focus processing on the area of interest.

## Spatial Subsetting of NISAR RSLC Data

The original NISAR RSLC scenes were spatially subsetted to extract the area covering the Langtang region of Nepal. This reduced the data volume and restricted processing to the region of interest.

The subset extents are represented by azimuth and range pixel indices, along with their corresponding geographic bounding coordinates.

| Parameter | Reference RSLC (19 August 2026) | Secondary RSLC (31 August 2026) |
|---|---:|---:|
| Azimuth start index | 11145 | 10862 |
| Azimuth end index | 15764 | 15387 |
| Range start index | 16047 | 16047 |
| Range end index | 21503 | 21503 |
| Minimum Latitude | 28.152334° N | 28.153903° N |
| Maximum Latitude | 28.396873° N | 28.394791° N |
| Minimum Longitude | 85.346926° E | 85.347506° E |
| Maximum Longitude | 85.667876° E | 85.667316° E |
| Coordinate Reference System | EPSG:4326 | EPSG:4326 |

The resulting subset files are:

**Reference RSLC (19 August 2026):**

`NISAR_L1_PR_RSLC_028_098_A_016_4005_DHDH_A_20260819T233918_20260819T233953_P05023_N_F_J_001_subset_az11145-15764_rg16047-21503.h5`

**Secondary RSLC (31 August 2026):**

`NISAR_L1_PR_RSLC_029_098_A_016_4005_DHDH_A_20260831T233918_20260831T233952_P05023_N_F_J_001_subset_az10862-15387_rg16047-21503.h5`

Both acquisitions use the same range-index interval, while their azimuth-index intervals differ slightly.

Note: The geographic coordinates represent the minimum and maximum latitude and longitude of the subset bounding polygons. They describe the approximate geographic extent, not a rectangular footprint.

## DEM Preparation

A Digital Elevation Model (DEM) was prepared for the study area and used during interferometric processing and geocoding.

The DEM was converted to ellipsoidal heights before being supplied to the ISCE3 workflow. The height conversion follows the relationship:

h = H + N

where:
- h = Ellipsoidal height
- H = Orthometric height
- N = Geoid undulation

Note: The original DEM product and the specific geoid model used for the conversion should be added once confirmed.

## Repository Structure

The repository contains the configuration files, processing scripts, and Python codes used in the tutorial.

- config/       : ISCE3 workflow configuration files
- Data/         : DEM subset
- Codes/      : Python scripts for data inspection, visualization, and analysis

## Processing Workflow

The tutorial follows these steps:

1. Inspect the NISAR RSLC HDF5 products and their metadata.
2. Spatially subset the reference and secondary RSLC scenes over Langtang.
3. Prepare the DEM in the required height reference.
4. Configure the ISCE3 InSAR workflow.
5. Run the interferometric processing workflow.
6. Inspect and visualize the generated products using Python.

The processing is performed using ISCE3.

Example command to run the workflow:

python -m nisar.workflows.insar config/nepal_insar.yaml

## Output Products

The ISCE3 workflow generates the following interferometric products:

- RIFG: Radar-coordinate interferometric product.
- RUNW: Radar-coordinate unwrapped interferometric product.
- GUNW: Geocoded unwrapped interferometric product.

The tutorial also demonstrates the visualization and inspection of:

- Wrapped interferometric phase
- Coherence magnitude
- Unwrapped interferometric phase
- Connected components

The unwrapped phase represents an interferometric phase measurement. Further corrections and interpretation are required before estimating ground displacement.

## Software and Dependencies

The tutorial uses:

- Ubuntu/Linux
- Conda
- ISCE3
- Python
- h5py
- NumPy
- Matplotlib
- GDAL
- pyproj
- ruamel.yaml
- SNAPHU and related ISCE3 workflow dependencies

## Special Acknowledgements

Special thanks to:

- Dr. Unmesh Khati, Associate Professor, IIT Tirupati
- Dr. A. B. Narayan, Assistant Professor, IIT Tirupati
- Mr. Shouvik Bhattacharjee, PhD Scholar, IIT Tirupati

Their guidance and support are gratefully acknowledged.

## Event

This tutorial was presented at the IEEE GRSS NISAR Winter School 2026, held at the Indian Institute of Technology (IIT) Indore, India.
