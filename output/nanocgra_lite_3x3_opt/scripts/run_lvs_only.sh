#!/bin/sh
# Fresh extraction and LVS in an isolated worktree; no routing or GDS changes.
set -eu
: "${UPRJ_ROOT:?set UPRJ_ROOT to the repository root}"
: "${PDK_ROOT:?set PDK_ROOT to the directory containing gf180mcuD}"
SOURCE_ROOT="$UPRJ_ROOT"
REL=output/nanocgra_lite_3x3_opt
PKG="$SOURCE_ROOT/$REL"
RESULTS="${LVS_RESULTS_DIR:-$PKG/reports/lvs/latest}"
MAGIC_BIN="${MAGIC_BIN:-magic}"
NETGEN_BIN="${NETGEN_BIN:-netgen}"
mkdir -p "$RESULTS"
rm -f "$RESULTS/netgen.complete" "$RESULTS/extraction.complete"
python3 "$PKG/scripts/repair_powered_netlist.py" \
  --verilog "$PKG/pnr/nanocgra_lite_3x3_opt.pnr.pwr.v" \
  --def-file "$PKG/pnr/nanocgra_lite_3x3_opt.def" \
  --cdl "$PDK_ROOT/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/cdl/gf180mcu_fd_sc_mcu7t5v0.cdl" --check
scratch=$(mktemp -d)
for file in gds/nanocgra_lite_3x3_opt.gds \
  pnr/nanocgra_lite_3x3_opt.pnr.pwr.v reports/lvs/extract_gds.tcl \
  reports/lvs/normalize_magic_devices.py reports/lvs/verilog_to_lvs_spice.py \
  reports/lvs/run_lvs_final.tcl; do
  mkdir -p "$scratch/$REL/$(dirname "$file")"
  cp "$PKG/$file" "$scratch/$REL/$file"
done
export UPRJ_ROOT="$scratch"
"$MAGIC_BIN" -dnull -noconsole \
  -rcfile "$PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc" \
  "$scratch/$REL/reports/lvs/extract_gds.tcl" > "$RESULTS/magic_extract.log" 2>&1
test -s "$scratch/$REL/reports/lvs/extraction.complete"
"$NETGEN_BIN" -batch source "$scratch/$REL/reports/lvs/run_lvs_final.tcl" > "$RESULTS/netgen.log" 2>&1
test -s "$scratch/$REL/reports/lvs/netgen.complete"
for file in comp_final.out netgen.complete extraction.complete; do
  cp "$scratch/$REL/reports/lvs/$file" "$RESULTS/$file"
done
printf 'Fresh LVS passed. Reports: %s\nIsolated inputs/extraction: %s\n' "$RESULTS" "$scratch"
