"""Transmission-line results must be independent of which ports are saved."""

import csv
import math
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest


BINARY = pathlib.Path(sys.argv.pop(1)).resolve()
DRIVE = "V1 D 0 PWL(0 0 2p 0 8p 1m 14p -1m 20p 0)\nRS D A 50\n"


class LineHistory(unittest.TestCase):
    def simulate(self, circuit, mode, probes, tran):
        deck = f"{circuit}.tran {tran}\n.print {probes}\n.end\n"
        with tempfile.TemporaryDirectory(prefix="line-history-") as tmp:
            result = subprocess.run(
                [str(BINARY), "-m", "1", "-V", "1", "-a", str(mode), "-o", "out.csv"],
                cwd=tmp, input=deck, capture_output=True, text=True, timeout=10)
            log = result.stdout + result.stderr
            self.assertEqual(result.returncode, 0, log)
            with (pathlib.Path(tmp) / "out.csv").open() as stream:
                header, *rows = csv.reader(stream)
            self.assertEqual(header, ["time", *probes.split()])
            self.assertGreater(len(rows), 1)
            self.assertTrue(all(len(row) == len(header) and all(math.isfinite(float(v)) for v in row)
                                for row in rows))
            return rows, log

    def compare(self, circuit, outputs, ports, tran="1p 64p 0 1p 0 DST", retry=False):
        for mode in (0, 1):
            with self.subTest(mode=mode, circuit=circuit):
                sparse, log = self.simulate(circuit, mode, outputs, tran)
                expanded, _ = self.simulate(circuit, mode, outputs + " " + ports, tran)
                self.assertEqual(sparse, [row[:len(sparse[0])] for row in expanded])
                self.assertTrue(any(float(row[1]) != 0 for row in sparse))
                if retry:
                    step = float(re.search(r"Effective timestep \(s\):\s*(\S+)", log)[1])
                    self.assertLess(step, 5e-12)
                    fine, _ = self.simulate(circuit, mode, outputs, tran.replace("5p", f"{step:.17g}", 1))
                    self.assertEqual(sparse, fine)

    def test_shared_node_and_wraparound(self):
        # Mismatched loads send reflections back through both current histories.
        for delay in (7, 63, 64, 80):
            lines = ["T1 A 0 B 0 Z0=50 TD=1p\n", f"T2 A 0 C 0 Z0=50 TD={delay}p\n"]
            for order in (lines, lines[::-1]):
                self.compare(DRIVE + "".join(order) + "RL B 0 33\nRC C 0 75\n",
                             "I(RL) I(RC)", "V(A) V(B) V(C) I(T1) I(T2)")

    def test_differential_and_reversed_ports(self):
        self.compare(DRIVE + "VR R 0 DC 0.0002\nT1 A R 0 B Z0=50 TD=3p\nRL B 0 33\n",
                     "I(RL)", "V(A) V(R) V(B) I(T1)", "1p 64p 0 1p 0")

    def test_initial_sample(self):
        self.compare("C1 A 0 1p IC=1m\nT1 A 0 B 0 Z0=50 TD=3p\nRL B 0 50\n",
                     "I(RL)", "V(A) V(B) I(T1)")

    def test_timestep_retry(self):
        self.compare("C1 N 0 1p IC=1m\nB1 N 0 JM\n.model JM JJ(RTYPE=0 IC=0 RN=100 CAP=0)\n"
                     "T1 N 0 B 0 Z0=50 TD=10p\nRL B 0 50\n",
                     "I(RL)", "V(N) V(B) I(T1)", "5p 100p 0 5p 0 DST", retry=True)


if __name__ == "__main__":
    unittest.main()
