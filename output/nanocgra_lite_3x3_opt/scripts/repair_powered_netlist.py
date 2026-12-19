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


def repair(verilog, routed_def, check=False):
    components = re.search(r"\bCOMPONENTS\s+\d+\s*;(.*?)END COMPONENTS", routed_def, re.S)
    specials = re.search(r"\bSPECIALNETS\s+\d+\s*;(.*?)END SPECIALNETS", routed_def, re.S)
    if not components or not specials:
        raise ValueError("routed DEF requires COMPONENTS and SPECIALNETS")
    masters = dict(re.findall(r"^\s*-\s+(\S+)\s+(\S+)\s+", components[1], re.M))
    for net, pin, use in (("vdd", "VDD", "POWER"), ("vss", "VSS", "GROUND")):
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
        missing = []
        for pin, net in (("VDD", "vdd"), ("VSS", "vss")):
            if pin in pins and pins[pin] != net:
                raise ValueError(f"conflicting {pin} on {name}: {pins[pin]}")
            if pin not in pins:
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
    args = parser.parse_args()
    result, count, changed = repair(args.verilog.read_text(), args.def_file.read_text(), args.check)
    if not args.check:
        args.verilog.write_text(result)
    print(f"PASS: {count} DEF-matched instances; {changed} instances repaired; explicit VDD/VSS complete")


if __name__ == "__main__":
    main()
