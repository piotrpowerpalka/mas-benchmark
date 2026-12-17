import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import gen_compose
import process_res


class SmokeTests(unittest.TestCase):
    def test_generator_and_small_log_parser_smoke(self):
        compose = gen_compose.gen_compose(
            "prosody", 1, 2, 1, 10, "inform", 1, seed=7
        )
        self.assertIn("services:", compose)
        self.assertIn("mas0:", compose)

        log_path = (
            Path(__file__).parent
            / "fixtures"
            / "logs_docker-compose-jade-c1-n2-r1-ms10-inform-g1-m1GB-cpu1-seed7.yaml.log"
        )
        run = process_res.analyze_log(log_path, "smoke-test", False)

        self.assertEqual(run["config"]["platform"], "jade")
        self.assertEqual(run["message_stats"]["count"], 1)
        self.assertEqual(run["message_stats"]["mean"], 1_000_000.0)
        self.assertEqual(run["messages_lost"], 0)


if __name__ == "__main__":
    unittest.main()
