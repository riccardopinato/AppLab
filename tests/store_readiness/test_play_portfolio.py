"""Portfolio census invariants — no Play readiness claims."""
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import check_play_portfolio as p
class PortfolioCensusTests(unittest.TestCase):
    def test_complete_portfolio_source(self):
        apps,infra=p.validate()
        self.assertEqual((apps,infra),(31,14))
if __name__=="__main__":
    unittest.main()
