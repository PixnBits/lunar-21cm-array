#!/usr/bin/env bash
# Pauli LROC NAC stereo DEM pilot (3.0 m/px), reproducible ASP + ISIS commands.
#
# The 2027-01-01 products already exist under WORK. Pass --run to execute the
# seven stages again. Without --run this script only checks the pinned tools.
# Rasters stay in WORK. This script does not copy them into the git repository.
#
# Stages 1-5 match the driver that wrote /tmp/pauli-nac-run.log. Stages 6-7
# are the corrected alignment: the stereo point cloud is the reference, the
# LOLA CSV is the source, and max-displacement is 100 m. The driver's 16 s
# stages 6-7 used the opposite cloud order and were superseded.
#
# Pinned tools, recorded from the ASP 3.8.0 banner and the conda package that
# supplied ISIS, GDAL, and Python:
#   NASA Ames Stereo Pipeline 3.8.0 (Build ID 25b02489d, Build date 2026-12-19,
#   Vision Workbench 3.8.0)
#   ISIS 2026.12.07 (ngt3.8.0_linux_64_1)
#   GDAL 3.12.2
#   Python 3.13.18
set -euo pipefail

ASP_MAMBA=/mnt/common/projects/lunar-21cm-array-data/asp-env/bin/micromamba
ASP_ENV=asp
ASP_PREFIX=/mnt/common/projects/lunar-21cm-array-data/asp-env/root/envs/asp
export MAMBA_ROOT_PREFIX=/mnt/common/projects/lunar-21cm-array-data/asp-env/root
ISISDATA=/mnt/common/projects/lunar-21cm-array-data/isisdata
RAW=/mnt/common/projects/lunar-21cm-array-data/pauli-nac/raw
WORK=/mnt/common/projects/lunar-21cm-array-data/pauli-nac/run1
LOLA=/mnt/common/projects/lunar-21cm-array-data/pauli-nac/lola/pauli_lola_rdr.csv
COARSE="${ISISDATA}/base/dems/ldem_128ppd_Mar2011_clon180_radius_pad.cub"
SRS="+proj=stere +lat_0=-44.1 +lon_0=137.2 +k=1 +x_0=0 +y_0=0 +a=1737400 +b=1737400 +units=m +no_defs"

export ISISDATA

asp() {
  "$ASP_MAMBA" run -n "$ASP_ENV" "$@"
}

require_text() {
  local haystack=$1
  local needle=$2
  if [[ "$haystack" != *"$needle"* ]]; then
    echo "version check failed: missing ${needle}" >&2
    exit 1
  fi
}

check_versions() {
  local banner
  banner="$(asp point2dem --version 2>&1)"
  require_text "$banner" "NASA Ames Stereo Pipeline 3.8.0"
  require_text "$banner" "Build ID: 25b02489d"
  require_text "$banner" "Build date: 2026-12-19"
  require_text "$banner" "NASA Vision Workbench 3.8.0"
  require_text "$banner" "GDAL 3.12.2"
  local isis_meta="${ASP_PREFIX}/conda-meta/isis-2026.12.07-ngt3.8.0_linux_64_1.json"
  if [[ ! -f "$isis_meta" ]]; then
    echo "version check failed: missing ${isis_meta}" >&2
    exit 1
  fi
  asp python3 -c 'import sys; from osgeo import gdal; assert sys.version.startswith("3.13.18"), sys.version; assert gdal.__version__ == "3.12.2", gdal.__version__'
}

if [[ "${1:-}" != "--run" ]]; then
  check_versions
  echo "Pinned ASP 3.8.0, ISIS 2026.12.07 (ngt3.8.0_linux_64_1), GDAL 3.12.2, and Python 3.13.18 match. Pass --run to execute the seven stages."
  exit 0
fi

check_versions
mkdir -p "$WORK/mosaic" "$WORK/ba" "$WORK/map" "$WORK/stereo" "$WORK/align" "$WORK/dem_raw" "$WORK/dem_aligned"
cd "$WORK"

# Stage 1. Mosaic each NAC observation (LE + RE) to one ISIS cube.
asp lronac2mosaic.py --spiceinit-options="web=yes" -t 16 \
  -o "$WORK/mosaic" \
  "$RAW/M1431899466LE.IMG" "$RAW/M1431899466RE.IMG"
asp lronac2mosaic.py --spiceinit-options="web=yes" -t 16 \
  -o "$WORK/mosaic" \
  "$RAW/M1431913497LE.IMG" "$RAW/M1431913497RE.IMG"

LEFT="$WORK/mosaic/M1431899466LE.lronaccal.lronacecho.noproj.mosaic.norm.cub"
RIGHT="$WORK/mosaic/M1431913497LE.lronaccal.lronacecho.noproj.mosaic.norm.cub"

# Stage 2. Bundle adjustment on the Moon datum.
asp bundle_adjust "$LEFT" "$RIGHT" --datum D_MOON --threads 16 -o "$WORK/ba/run"

# Stage 3. Mapproject both cubes at 1.0 m/px onto the coarse LDEM prior.
# Same argument order as the 2027-01-01 driver: coarse DEM, cube, output.
asp mapproject --t_srs "$SRS" --tr 1.0 --t_projwin -2500 -2500 2500 2500 \
  --bundle-adjust-prefix "$WORK/ba/run" --threads 16 \
  "$COARSE" "$LEFT" "$WORK/map/left_map.tif"
asp mapproject --t_srs "$SRS" --tr 1.0 --t_projwin -2500 -2500 2500 2500 \
  --bundle-adjust-prefix "$WORK/ba/run" --threads 16 \
  "$COARSE" "$RIGHT" "$WORK/map/right_map.tif"

# Stage 4. MGM stereo. Mapprojected images, ISIS cameras, coarse DEM.
asp parallel_stereo \
  --stereo-algorithm asp_mgm \
  --alignment-method none \
  --bundle-adjust-prefix "$WORK/ba/run" \
  --processes 8 \
  --threads-multiprocess 2 \
  --threads-singleprocess 16 \
  "$WORK/map/left_map.tif" "$WORK/map/right_map.tif" \
  "$LEFT" "$RIGHT" \
  "$WORK/stereo/run" \
  "$COARSE"

# Stage 5. Unaligned 3.0 m/px DEM, intersection-error image, and orthoimage.
# --threads 16 and the L texture match the 2027-01-01 point2dem log.
asp point2dem --t_srs "$SRS" --tr 3.0 --errorimage --orthoimage --threads 16 \
  "$WORK/stereo/run-PC.tif" "$WORK/stereo/run-L.tif" \
  -o "$WORK/dem_raw/pauli_nac_3m_raw"

# Stage 6. pc_align. The dense stereo point cloud is the reference.
# The sparse LOLA RDR CSV is the source. Do not swap those two arguments.
asp pc_align \
  --max-displacement 100 \
  --datum D_MOON \
  --csv-format "1:lon,2:lat,3:height_above_datum" \
  --save-inv-transformed-reference-points \
  --threads 16 \
  "$WORK/stereo/run-PC.tif" \
  "$LOLA" \
  -o "$WORK/align/run"

# Stage 7. LOLA-aligned 3.0 m/px DEM and intersection-error image.
asp point2dem --t_srs "$SRS" --tr 3.0 --errorimage --threads 16 \
  "$WORK/align/run-trans_reference.tif" \
  -o "$WORK/dem_aligned/pauli_nac_3m_aligned"
