"""uAgents agent implementation for the query workload."""

from benchmarkAgent import BenchmarkAgent
from tools import new_conversation_id


class QueryAgent(BenchmarkAgent):
    """Send queries and answer incoming queries with inform messages."""

    async def send_periodic_message(self, ctx):
        """Send one query to a random peer."""
        recipient = self.rng.choice(self.other_addresses)
        await self.send_benchmark_message(
            ctx,
            recipient,
            "query",
            new_conversation_id(),
        )

    async def handle_benchmark_message(self, ctx, sender, message):
        """Answer an incoming query with an inform response."""
        if message.performative == "query":
            await self.send_benchmark_message(
                ctx,
                sender,
                "inform",
                message.conversation_id,
            )
