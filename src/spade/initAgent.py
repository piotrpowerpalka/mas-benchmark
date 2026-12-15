"""SPADE initialization agent for the benchmark."""

import asyncio
from spade.agent import Agent
from spade.behaviour import OneShotBehaviour, CyclicBehaviour
from spade.message import Message
from tools import *  
import random
import string
import time
import uuid
import datetime


class initAgent(Agent):
    """Send the benchmark start message to all workload agents."""
        
    async def setup(self):
        """Schedule the one-shot initialization behaviour."""
        print("Agent {} starting...".format(self.name))
        b = self.SendInitBehviour()
        self.add_behaviour(b)

    class SendInitBehviour(OneShotBehaviour):
        """Dispatch initialization messages to all workload agents."""

        async def run(self):
            """Send each agent the common start payload."""

            for cnt in range(0, self.agent.get("numagents")):
                tojid = F"agent{cnt}@{self.agent.get('server')}"
                msg = Message( to=tojid, sender=self.agent.name)
                msg.set_metadata("reply_with", str(uuid.uuid4()))   
                msg.body = "Start"

                logMessage(msg, "S")
                await self.send(msg)
            print("BENCHMARK_START_DISPATCHED", flush=True)
