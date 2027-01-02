#!/usr/bin/env bash
# Pauli LROC NAC stereo DEM pilot (3.0 m/px), reproducible ASP + ISIS commands.
#
# The 2027-01-01 products already exist under WORK. Pass --run to execute the
# seven stages again. Pass --verify to hash the pinned inputs and SPICE kernels
# and exit. That check is read-only. Without --run or --verify this script only
# checks the pinned tools. --accept-new-data waives a raw NAC image hash
# mismatch on --verify or --run. It does not waive a SPICE kernel, including
# the shape model, the LOLA CSV, or the coarse DEM. --accept-new-data does not
# start the pipeline and does not verify on its own.
#
# Rasters stay in WORK. This script does not copy them into the git repository.
#
# Stages 1-5 match the driver that wrote /tmp/pauli-nac-run.log. The original
# stage 1 called spiceinit with web=yes. This script now passes the kernels
# pinned in data/pauli_nac_manifest_v1.json with web=no and a local shape model.
# ISIS scans every existing kernel directory for kernels.????.db before it
# applies those arguments. The installed lro ck, pck, spk, and tspk directories
# have no such file. --run builds a temporary data root outside WORK. That
# root links only an allowlist of installed entries and replaces lro ck, pck,
# spk, and tspk with databases that name only the pinned files. Other names,
# including kernels-untrusted directories, are not linked. The installed tree
# is not modified.
# Stages 6-7 are the corrected alignment: the stereo point cloud is the
# reference, the LOLA CSV is the source, and max-displacement is 100 m.
# The driver's stages 6-7 used the opposite order, with LOLA as the reference,
# the stereo cloud as the source, and max-displacement 500 m. That pc_align
# produced a 1223.278 m translation and a maximum displacement of 2067.5172 m
# (measured), which exceeded max-displacement, and the median error over
# 100,000 sampled source points worsened from 63.8665 m to 78.6238 m (measured).
# Those stages were superseded.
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
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PAULI_NAC_PYTHON:-python3}"
ACCEPT_NEW_DATA=0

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

# Reject a symlink at this path or any ancestor. Do not resolve or follow links.
reject_symlink_chain() {
  local current=$1
  while true; do
    if [[ -L "$current" ]]; then
      echo "refusing symlink: ${current}" >&2
      exit 1
    fi
    local parent
    parent="$(dirname -- "$current")"
    if [[ "$parent" == "$current" ]]; then
      return 0
    fi
    current=$parent
  done
}

# Check WORK before mkdir. A symlink ancestor, a symlinked WORK, or any symlink
# already inside WORK is refused. find -P does not follow links.
reject_work_symlinks() {
  reject_symlink_chain "$WORK"
  if [[ -L "$WORK" ]]; then
    echo "refusing symlink: ${WORK}" >&2
    exit 1
  fi
  if [[ -e "$WORK" && ! -d "$WORK" ]]; then
    echo "work path is not a directory: ${WORK}" >&2
    exit 1
  fi
  if [[ -d "$WORK" ]]; then
    local link
    link="$(find -P "$WORK" -type l -print -quit)"
    if [[ -n "$link" ]]; then
      echo "refusing symlink inside work directory: ${link}" >&2
      exit 1
    fi
  fi
}

verify_inputs() {
  if [[ "${ACCEPT_NEW_DATA}" == "1" ]]; then
    PYTHONPATH="$REPO" "$PYTHON" -m sim.pauli_nac_integrity --verify --accept-new-data
  else
    PYTHONPATH="$REPO" "$PYTHON" -m sim.pauli_nac_integrity --verify
  fi
}

spiceinit_option_string() {
  PYTHONPATH="$REPO" "$PYTHON" -m sim.pauli_nac_integrity --print-spiceinit-options
}

run_stages() {
  local spice_opts
  spice_opts="$(spiceinit_option_string)"
  case "$spice_opts" in
    *web=yes*)
      echo "spiceinit options include web=yes" >&2
      exit 1
      ;;
    *web=no*)
      ;;
    *)
      echo "spiceinit options do not force web=no" >&2
      exit 1
      ;;
  esac

  # Outside WORK, so the work-directory symlink check does not see this tree.
  # The trap stores the path now; a function-local variable would already be
  # gone when the shell exits.
  local overlay quoted
  overlay="$(mktemp -d /tmp/pauli-nac-isisdata.XXXXXX)"
  quoted="$(printf '%q' "$overlay")"
  trap "rm -rf -- $quoted" EXIT
  PYTHONPATH="$REPO" "$PYTHON" -m sim.pauli_nac_integrity --write-isisdata-overlay "$overlay"
  export ISISDATA="$overlay"

  check_versions
  mkdir -p "$WORK/mosaic" "$WORK/ba" "$WORK/map" "$WORK/stereo" "$WORK/align" "$WORK/dem_raw" "$WORK/dem_aligned"
  cd "$WORK"

  # Stage 1. Mosaic each NAC observation (LE + RE) to one ISIS cube.
  # web=no and the pinned kernels are passed explicitly. ISIS must not use the web service.
  asp lronac2mosaic.py --spiceinit-options="$spice_opts" -t 16 \
    -o "$WORK/mosaic" \
    "$RAW/M1431899466LE.IMG" "$RAW/M1431899466RE.IMG"
  asp lronac2mosaic.py --spiceinit-options="$spice_opts" -t 16 \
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
}

main() {
  local do_run=0
  local do_verify=0
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --run)
        do_run=1
        ;;
      --verify)
        do_verify=1
        ;;
      --accept-new-data)
        ACCEPT_NEW_DATA=1
        ;;
      *)
        echo "unknown argument: $1" >&2
        exit 2
        ;;
    esac
    shift
  done
  if [[ "$do_run" == "1" && "$do_verify" == "1" ]]; then
    echo "pass only one of --run and --verify" >&2
    exit 2
  fi
  if [[ "$ACCEPT_NEW_DATA" == "1" && "$do_run" == "0" && "$do_verify" == "0" ]]; then
    echo "--accept-new-data does not start the pipeline and does not verify on its own." >&2
    exit 2
  fi
  if [[ "$do_verify" == "1" ]]; then
    verify_inputs
    exit 0
  fi
  if [[ "$do_run" == "0" ]]; then
    check_versions
    echo "Pinned ASP 3.8.0, ISIS 2026.12.07 (ngt3.8.0_linux_64_1), GDAL 3.12.2, and Python 3.13.18 match. Pass --run to execute the seven stages."
    exit 0
  fi
  reject_work_symlinks
  verify_inputs
  run_stages
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
