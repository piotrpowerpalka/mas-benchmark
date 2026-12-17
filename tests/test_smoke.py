import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import gen_compose
import process_res


class SmokeTests(unittest.TestCase):
    def test_generator_and_small_log_parser_smoke(self):
        compose = gen_compose.gen_compose(
            "prosody", 3, 10, 1, 10, "inform", 1, seed=7
        )
        self.assertIn("services:", compose)
        self.assertIn("mas0:", compose)

        with tempfile.TemporaryDirectory() as directory:
            log_path = Path(directory) / (
                "logs_docker-compose-jade-c3-n10-r1-ms10-inform-g1-m1GB-cpu1-seed7.yaml.log"
            )
            log_path.write_text(
                "\n".join(
                    [
                        "INFO | init;running;agent0;2025-01-01T10:00:00",
                        "INFO | agent0;agent1;inform;rw(1);cid(1);S;2025-01-01T10:00:01",
                        "INFO | agent0;agent1;inform;rw(1);cid(1);R;2025-01-01T10:00:02",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            run = process_res.analyze_log(log_path, "smoke-test", False)

        self.assertEqual(run["config"]["platform"], "jade")
        self.assertEqual(run["message_stats"]["count"], 1)
        self.assertEqual(run["message_stats"]["mean"], 1_000_000.0)
        self.assertEqual(run["messages_lost"], 0)


if __name__ == "__main__":
    unittest.main()
