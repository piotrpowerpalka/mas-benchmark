"""uAgents agent implementation for the inform workload."""

from benchmarkAgent import BenchmarkAgent
from tools import new_conversation_id


class InformAgent(BenchmarkAgent):
    """Send unsolicited inform messages to peer agents."""

    async def send_periodic_message(self, ctx):
        """Send one inform message to a random peer."""
        recipient = self.rng.choice(self.other_addresses)
        await self.send_benchmark_message(
            ctx,
            recipient,
            "inform",
            new_conversation_id(),
        )
