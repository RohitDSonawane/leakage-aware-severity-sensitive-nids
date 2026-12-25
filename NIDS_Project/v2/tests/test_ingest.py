import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "ingest"))
import common as c


class TestCommon(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(c.clean_label("Web Attack \x96 XSS"), "Web Attack - XSS")
        self.assertEqual(c.clean_label("DoS Hulk - Attempted"), "DoS Hulk - Attempted")
        self.assertTrue(c.is_attempted(c.clean_label("Botnet -  attempted")))

    def test_families(self):
        for lab, fam in {"BENIGN": "Benign", "DDoS": "DDoS", "DoS Hulk": "DoS", "Heartbleed": "Heartbleed",
                         "FTP-Patator": "Brute Force", "Web Attack - Brute Force": "Web Attack", "Botnet": "Bot",
                         "Infiltration - Portscan": "Port Scan", "Infiltration": "Infiltration"}.items():
            self.assertEqual(c.family(lab), fam)
        with self.assertRaises(ValueError):
            c.family("something new")

    def test_identifiers_are_not_features(self):
        cols = ["id", "Flow ID", "Src IP", "Src Port", "Dst IP", "Dst Port", "Timestamp", "Flow Duration", "Label", "Attempted Category"]
        self.assertEqual(c.feature_columns(cols), ["Dst Port", "Flow Duration"])

    def test_days_and_times(self):
        self.assertEqual({c.day_of(s) for s in ("friday", "Friday-WorkingHours-Morning.pcap_ISCX", "Friday-WorkingHours.pcap_ISCX")}, {"friday"})
        t = c.parse_times(["5/7/2017 8:42", "5/7/2017 12:19", "5/7/2017 1:47", "03/07/2017 04:11:40"], "O17L")
        self.assertEqual([str(v) for v in t], ["2017-07-05 08:42:00", "2017-07-05 12:19:00", "2017-07-05 13:47:00", "2017-07-03 16:11:40"])

    def test_digests(self):
        x = np.array([[1.0, 0.0], [1.0, -0.0], [1.0, np.nan], [1.0, np.nan], [1.0, 1e-300]])
        d = c.row_digests(x)
        self.assertEqual(d[0], d[1])
        self.assertEqual(d[2], d[3])
        self.assertEqual(len({v.tobytes() for v in d}), 3)


if __name__ == "__main__":
    unittest.main()
