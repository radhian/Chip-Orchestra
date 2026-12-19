# D04 powered-netlist correction — December 19, 2026

Status: explicit supply export repaired; fresh LVS pending.

The committed powered Verilog omitted VDD/VSS on 8,564 instances, starting
with `repeater1` and including CTS buffers and physical fillers. The final
routed DEF declares wildcard VDD on vdd and VSS on vss. The repair script
uses those declarations and requires exact agreement of all 15,936 instance
names and cell masters before writing the corrected export.

Validation performed:

- All 15,936 instances now explicitly connect VDD(vdd) and VSS(vss).
- Every original non-supply connection and every instance/master is preserved.
- Reapplying the repair produces identical content.
- Missing supplies, conflicting supplies, and DEF instance/master differences
  are rejected.
- The LVS Verilog-to-SPICE converter no longer silently supplies absent pins.
- The flow checks the entire powered export against the final DEF.

This is a DEF-backed correction of the existing export, not a fresh OpenROAD
database export. No layout or PDN geometry was changed. Canonical GDS SHA-256:
`86ddf6632c6b5ce20c446bf1c9d8382fe6b4a6f62f8a2c8058507f67d50ccef2`.

Fresh Magic extraction and Netgen LVS could not be run on this Windows host:
OpenROAD, Magic, Netgen and the GF180 standard-cell CDL are unavailable; WSL
has only docker-desktop and the Docker engine is not running. Existing LVS
logs and completion markers predate this correction and are not evidence
for this corrected export. Bailey reported his own local correction passes
LVS in issue #51; that result is separate from our pending verification.

Before final submission, run fresh extraction from the submitted GDS and
`reports/lvs/run_lvs_final.tcl` with the official PDK, and publish the new log
and comparison with the corrected netlist. Do not reroute or regenerate GDS
merely to repair this export. Physical PDN strength remains an open concern
from Bailey's review and requires separate layout changes and verification.

Check the repaired export:

```sh
python3 scripts/repair_powered_netlist.py \
  --verilog pnr/nanocgra_lite_3x3_opt.pnr.pwr.v \
  --def-file pnr/nanocgra_lite_3x3_opt.def --check
```
