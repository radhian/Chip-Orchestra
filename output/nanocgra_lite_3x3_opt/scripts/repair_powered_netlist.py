#!/usr/bin/env python3
"""Restore explicit GF180 supply pins declared by the final routed DEF.

This repairs a Verilog export only; it does not establish physical connectivity
or replace LVS. Refuse instance/master differences or conflicting supply pins.
"""
import argparse
import re
from pathlib import Path

INSTANCE = re.compile(r"\b(gf180mcu_fd_sc_mcu7t5v0__\w+)\s+(\S+)\s*\((.*?)\);", re.S)
CONNECTION = re.compile(r"\.([A-Za-z0-9_]+)\s*\(\s*([^()]*)\s*\)")


def repair(verilog, routed_def, check=False, cell_pins=None):
    components = re.search(r"\bCOMPONENTS\s+\d+\s*;(.*?)END COMPONENTS", routed_def, re.S)
    specials = re.search(r"\bSPECIALNETS\s+\d+\s*;(.*?)END SPECIALNETS", routed_def, re.S)
    if not components or not specials:
        raise ValueError("routed DEF requires COMPONENTS and SPECIALNETS")
    masters = dict(re.findall(r"^\s*-\s+(\S+)\s+(\S+)\s+", components[1], re.M))
    supplies = {"VDD": "vdd", "VSS": "vss", "VNW": "vdd", "VPW": "vss"}
    for pin, net in supplies.items():
        if cell_pins is None and pin in {"VNW", "VPW"}:
            continue
        use = "POWER" if net == "vdd" else "GROUND"
        record = re.search(r"^\s*-\s+" + net + r"\s+(.*?);", specials[1], re.M | re.S)
        if not record or not re.search(r"\(\s*\*\s+" + pin + r"\s*\)", record[1]) or not re.search(r"\+\s+USE\s+" + use + r"\b", record[1]):
            raise ValueError(f"DEF does not declare wildcard {pin} on {net} ({use})")
    seen = set()
    changed = 0

    def fix(match):
        nonlocal changed
        cell, name, body = match.groups()
        if name in seen or masters.get(name) != cell:
            raise ValueError(f"duplicate or DEF instance/master mismatch: {name}")
        seen.add(name)
        pairs = CONNECTION.findall(body)
        pins = {pin: net.strip() for pin, net in pairs}
        if len(pins) != len(pairs):
            raise ValueError(f"duplicate pin on {name}")
        required = {"VDD", "VSS"}
        if cell_pins is not None:
            if cell not in cell_pins:
                raise ValueError(f"missing official CDL cell: {cell}")
            required = set(cell_pins[cell])
            if set(pins) - required:
                raise ValueError(f"pins absent from official CDL on {name}: {set(pins) - required}")
            if required - set(pins) - set(supplies):
                raise ValueError(f"missing non-supply CDL pins on {name}")
        missing = []
        for pin, net in supplies.items():
            if pin in pins and pins[pin] != net:
                raise ValueError(f"conflicting {pin} on {name}: {pins[pin]}")
            if pin in required and pin not in pins:
                missing.append(f".{pin}({net})")
        if not missing:
            return match[0]
        if check:
            raise ValueError(f"missing explicit supply pins on {name}")
        changed += 1
        return match[0][:-2] + ",\n    " + ",\n    ".join(missing) + ");"

    result = INSTANCE.sub(fix, verilog)
    if not seen or seen != set(masters):
        raise ValueError("Verilog and DEF instance sets differ")
    return result, len(seen), changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verilog", type=Path, required=True)
    parser.add_argument("--def-file", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--cdl", type=Path, help="official CDL; also require each cell's well pins")
    args = parser.parse_args()
    cell_pins = None
    if args.cdl:
        logical = re.sub(r"\r?\n[ \t]*\+", " ", args.cdl.read_text())
        cell_pins = {name: pins.split() for name, pins in re.findall(
            r"^[ \t]*\.subckt[ \t]+(\S+)[ \t]+([^\r\n]+)", logical, re.I | re.M)}
        if not cell_pins:
            raise ValueError("no official CDL cell definitions found")
    result, count, changed = repair(args.verilog.read_text(), args.def_file.read_text(), args.check, cell_pins)
    if not args.check:
        args.verilog.write_text(result)
    scope = "CDL supply/well pins" if cell_pins is not None else "VDD/VSS pins (well pins require --cdl)"
    print(f"PASS: {count} DEF-matched instances; {changed} instances repaired; explicit {scope} complete")


if __name__ == "__main__":
    main()
