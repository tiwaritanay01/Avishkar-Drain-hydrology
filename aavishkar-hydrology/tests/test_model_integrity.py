import hashlib
import os
import unittest
from swmm_api import read_inp_file


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class TestModelIntegrity(unittest.TestCase):
    ORIG_SRC = "sion_chunabhatti.inp"
    ORIG_COPY = os.path.join("models", "sion_chunabhatti_original.inp")
    GRAV = os.path.join("models", "sion_chunabhatti_gravity.inp")
    PUMP = os.path.join("models", "sion_chunabhatti_pumped.inp")

    def test_original_preserved_byte_for_byte(self):
        self.assertTrue(os.path.exists(self.ORIG_COPY))
        self.assertEqual(sha256(self.ORIG_SRC), sha256(self.ORIG_COPY))

    def test_all_models_parse_cleanly(self):
        for p in (self.ORIG_COPY, self.GRAV, self.PUMP):
            inp = read_inp_file(p)
            self.assertIn("DET_Basin", inp.STORAGE)
            self.assertIn("OUT_MahimCreek", inp.OUTFALLS)

    def test_gravity_variant_geometry_and_backflow(self):
        g = read_inp_file(self.GRAV)
        self.assertAlmostEqual(g.STORAGE["DET_Basin"].elevation, 3.60)
        self.assertAlmostEqual(g.STORAGE["DET_Basin"].depth_max, 2.20)
        c = g.CONDUITS["C_Det_Out"]
        self.assertAlmostEqual(c.offset_upstream, 0.0)
        self.assertAlmostEqual(c.offset_downstream, 0.0)
        # Positive slope check: (3.60 + 0.0) - (3.40 + 0.0) = +0.20 m
        slope = (g.STORAGE["DET_Basin"].elevation + c.offset_upstream) - (g.JUNCTIONS["J7"].elevation + c.offset_downstream)
        self.assertGreater(slope, 0.0)
        self.assertTrue(g.LOSSES["C_Det_Out"].has_flap_gate)
        self.assertTrue(g.ORIFICES["ORIF_Divert_2"].has_flap_gate)

    def test_pumped_variant_geometry_and_curve(self):
        p = read_inp_file(self.PUMP)
        self.assertAlmostEqual(p.STORAGE["DET_Basin"].elevation, 3.00)
        self.assertNotIn("C_Det_Out", p.CONDUITS)
        self.assertNotIn("C_Det_Out", p.XSECTIONS)
        self.assertIn("P_Det_Out", p.PUMPS)
        pump = p.PUMPS["P_Det_Out"]
        self.assertEqual(pump.from_node, "DET_Basin")
        self.assertEqual(pump.to_node, "J7")
        self.assertEqual(pump.curve_name, "PUMP_DET_CURVE")
        self.assertGreater(pump.depth_on, pump.depth_off)
        self.assertIn("PUMP_DET_CURVE", p.CURVES)

    def test_unmodified_network_outside_detention(self):
        orig = read_inp_file(self.ORIG_COPY)
        for path in (self.GRAV, self.PUMP):
            mod = read_inp_file(path)
            self.assertEqual(list(orig.JUNCTIONS.keys()), list(mod.JUNCTIONS.keys()))
            for jid, j in orig.JUNCTIONS.items():
                self.assertAlmostEqual(j.elevation, mod.JUNCTIONS[jid].elevation)
                self.assertAlmostEqual(j.depth_max, mod.JUNCTIONS[jid].depth_max)
            self.assertEqual(list(orig.SUBCATCHMENTS.keys()), list(mod.SUBCATCHMENTS.keys()))
            for cid in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"):
                self.assertIn(cid, mod.CONDUITS)
                self.assertAlmostEqual(orig.CONDUITS[cid].length, mod.CONDUITS[cid].length)
            # Every link references valid nodes
            all_nodes = set(mod.JUNCTIONS) | set(mod.STORAGE) | set(mod.OUTFALLS)
            for c in mod.CONDUITS.values():
                self.assertIn(c.from_node, all_nodes)
                self.assertIn(c.to_node, all_nodes)
            for o in mod.ORIFICES.values():
                self.assertIn(o.from_node, all_nodes)
                self.assertIn(o.to_node, all_nodes)
            if mod.PUMPS:
                for pm in mod.PUMPS.values():
                    self.assertIn(pm.from_node, all_nodes)
                    self.assertIn(pm.to_node, all_nodes)


if __name__ == "__main__":
    unittest.main()
