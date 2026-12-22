import importlib.util
import random
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class FakeAgent:
    def __init__(self, *, name, **kwargs):
        self.name = name
        self.address = name
        self.identity_seed = kwargs["seed"]

    def on_event(self, *_args, **_kwargs):
        return lambda handler: handler

    def on_message(self, *_args, **_kwargs):
        return lambda handler: handler


class AgentSeedTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "JDK not available")
    def test_jade_seed_and_payload_are_agent_specific_and_repeatable(self):
        source = """
import java.util.Random;

public class JadeSeedTest {
    public static void main(String[] args) {
        long seed = 213742189290L;
        long a = Tools.agentSeed(seed, Tools.agentIndex("agent0"));
        long b = Tools.agentSeed(seed, Tools.agentIndex("agent1"));
        long next = Tools.agentSeed(seed + 1, Tools.agentIndex("agent0"));
        if (a != seed * 1_000_003L || b != a + 1 || b == next)
            throw new AssertionError("incorrect agent seed");
        String first = Tools.randomContent(64, new Random(a));
        if (!first.equals(Tools.randomContent(64, new Random(a)))
                || first.equals(Tools.randomContent(64, new Random(b))))
            throw new AssertionError("incorrect payload stream");
        try {
            Tools.agentIndex("invalid");
            throw new AssertionError("invalid agent name accepted");
        } catch (IllegalArgumentException expected) {}
    }
}
"""
        with tempfile.TemporaryDirectory() as directory:
            harness = Path(directory) / "JadeSeedTest.java"
            harness.write_text(source, encoding="utf-8")
            sources = list((ROOT / "src" / "jade").glob("*.java"))
            subprocess.run(
                ["javac", "-cp", str(ROOT / "lib" / "jade.jar"), "-d", directory,
                 *map(str, sources), str(harness)],
                check=True, capture_output=True, text=True,
            )
            subprocess.run(
                ["java", "-cp", directory, "JadeSeedTest"],
                check=True, capture_output=True, text=True,
            )

    def test_uagents_workload_seed_is_agent_specific_and_repeatable(self):
        modules = {}
        for name in (
            "uagents", "uagents.mailbox", "uagents_core",
            "uagents_core.identity", "uagents_core.registration",
            "uagents_core.types", "tools",
        ):
            modules[name] = types.ModuleType(name)
        modules["uagents"].Agent = FakeAgent
        modules["uagents"].Context = object
        modules["uagents.mailbox"].AgentverseConnectRequest = object
        modules["uagents.mailbox"].register_in_agentverse = object
        modules["uagents_core.identity"].Identity = object
        modules["uagents_core.registration"].AgentProfile = object
        modules["uagents_core.registration"].RegistrationRequest = object
        modules["uagents_core.types"].DeliveryStatus = object
        for name in (
            "BenchmarkMessage", "log_init", "log_message", "new_reply_with",
            "random_payload",
        ):
            setattr(modules["tools"], name, object())
        modules["tools"].seed_phrase = lambda seed, agent_id: (seed, agent_id)

        spec = importlib.util.spec_from_file_location(
            "uagents_benchmark_seed_test", ROOT / "src" / "uagents" / "benchmarkAgent.py"
        )
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(module)

            def sequence(seed, agent_id):
                args = types.SimpleNamespace(seed=seed, transport="local", port=8000)
                agent = module.BenchmarkAgent(agent_id, args, {}, {}, None, None)
                return agent.identity_seed, [agent.rng.getrandbits(64) for _ in range(4)]

            first = sequence(77, 1)
            expected_rng = random.Random(77 * 1_000_003 + 1)
            self.assertEqual(first, sequence(77, 1))
            self.assertEqual(first[0], (77, 1))
            self.assertEqual(first[1], [expected_rng.getrandbits(64) for _ in range(4)])
            self.assertNotEqual(first[1], sequence(77, 0)[1])
            self.assertNotEqual(sequence(77, 1)[1], sequence(78, 0)[1])


if __name__ == "__main__":
    unittest.main()
