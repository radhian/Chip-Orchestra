# D04 powered-netlist correction ? December 19, 2026

Status: **fresh LVS PASS ? circuits match uniquely.**

The final powered export has been compared against a fresh Magic extraction
of the submitted canonical GDS using the official GF180 CDL and Netgen setup.
All 15,936 instances match the final routed DEF by name and cell master.

The earlier December 11 correction on main restored VDD/VSS on 8,564
instances. This fresh run additionally found missing well pins on 268 physical
cells (starting with PHY_0). These now explicitly connect VNW(vdd) and VPW(vss)
where required by each cell's official CDL definition and the DEF's wildcard
well-net declarations. Filltie cells only declare VDD/VSS and are unchanged.
Every original signal connection and cell instance is preserved.

Fresh results and provenance are in `2026-12-19/`:

- `magic_extract.log`: extraction of the unchanged submitted GDS.
- `netgen.log`: final unique match, 5,362 top-level devices and 5,367 nets
  on each side. Standard cells are checked hierarchically at transistor level.
- `comp_final.out`: detailed cell comparisons and equivalent top-level pin lists.
- `inputs.json`: hashes of the exact verified inputs and tool/PDK versions.
- `netgen.complete` and `extraction.complete`: fresh completion markers.

Tools: Magic 8.3.664; Netgen 1.5.321; GF180 PDK version
`54435919abffb937387ec956209f9cf5fd2dfbee`, variant gf180mcuD.
The existing installed Docker EDA image and complete Ciel cache were used.

The converter rejects missing required pins rather than inventing connections.
The DEF validator accepts official CDL input to enforce cell-specific supply
and well pins. Missing/conflicting supplies, wrong cell masters and undeclared
pins are rejected. Coupling capacitance extraction is disabled for LVS; this
avoids unnecessary parasitic generation without changing connectivity.

Reproduce on a configured EDA host:

```sh
export UPRJ_ROOT=/path/to/Chip-Orchestra
export PDK_ROOT=/path/to/pdks
sh "$UPRJ_ROOT/output/nanocgra_lite_3x3_opt/scripts/run_lvs_only.sh"
```

This isolates extraction from historical reports and does not reroute the design.
No GDS or PDN geometry changed. Canonical GDS SHA-256:
`86ddf6632c6b5ce20c446bf1c9d8382fe6b4a6f62f8a2c8058507f67d50ccef2`.
LVS checks connectivity; Bailey's concern about narrow physical PDN connections
remains separate and is not resolved by this export correction.
