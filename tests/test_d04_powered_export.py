"""Regression checks for DEF/CDL-backed supply export validation."""
import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "output/nanocgra_lite_3x3_opt/scripts/repair_powered_netlist.py"
SPEC = importlib.util.spec_from_file_location("d04_powered_export", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

DEF = """COMPONENTS 2 ;
- PHY_0 gf180mcu_fd_sc_mcu7t5v0__endcap + PLACED ( 0 0 ) N ;
- TAP_0 gf180mcu_fd_sc_mcu7t5v0__filltie + PLACED ( 0 0 ) N ;
END COMPONENTS
SPECIALNETS 2 ;
- vdd ( * VDD ) ( * VNW ) + USE POWER ;
- vss ( * VSS ) ( * VPW ) + USE GROUND ;
END SPECIALNETS
"""
VERILOG = """gf180mcu_fd_sc_mcu7t5v0__endcap PHY_0 (.VDD(vdd), .VSS(vss));
gf180mcu_fd_sc_mcu7t5v0__filltie TAP_0 (.VDD(vdd), .VSS(vss));
"""
CDL_PINS = {
    "gf180mcu_fd_sc_mcu7t5v0__endcap": ["VDD", "VNW", "VPW", "VSS"],
    "gf180mcu_fd_sc_mcu7t5v0__filltie": ["VDD", "VSS"],
}


class PoweredExportTests(unittest.TestCase):
    def test_missing_wells_rejected_even_when_vdd_vss_present(self):
        with self.assertRaises(ValueError):
            MODULE.repair(VERILOG, DEF, True, CDL_PINS)

    def test_cell_specific_repair_preserves_two_pin_filltie(self):
        result, count, changed = MODULE.repair(VERILOG, DEF, cell_pins=CDL_PINS)
        self.assertEqual((count, changed), (2, 1))
        self.assertIn(".VNW(vdd)", result)
        self.assertIn(".VPW(vss)", result)
        self.assertEqual(result.splitlines()[-1], VERILOG.splitlines()[-1])
        self.assertEqual(MODULE.repair(result, DEF, True, CDL_PINS)[2], 0)

    def test_well_repair_requires_declared_def_connection(self):
        with self.assertRaises(ValueError):
            MODULE.repair(VERILOG, DEF.replace("( * VNW )", ""), cell_pins=CDL_PINS)

    def test_conflicting_well_rejected(self):
        result, _, _ = MODULE.repair(VERILOG, DEF, cell_pins=CDL_PINS)
        with self.assertRaises(ValueError):
            MODULE.repair(result.replace(".VNW(vdd)", ".VNW(vss)"), DEF, True, CDL_PINS)


if __name__ == "__main__":
    unittest.main()
