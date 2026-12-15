"""SPADE agent implementation for the inform workload."""

from spade.agent import Agent
from spade.behaviour import OneShotBehaviour, CyclicBehaviour, PeriodicBehaviour
from spade.message import Message
from spade.template import Template 
from tools import *

import random
import string
import time
import uuid
import datetime


class informAgent(Agent):
    """Send unsolicited inform messages to peer agents."""

    async def setup(self):
        """Initialize deterministic workload state and message handlers."""
        self.rng = random.Random(self.get("seed") * 1_000_003 + int(self.name.split("@")[0].replace("agent", "")))
        self.started_workload = False

        self.repetitions = self.get("repetitions-num")
        self.period = self.get("period") / 1000

        self.agentsSet = []
        for cnt in range(0, self.get("numagents")):
            if cnt != int(self.name.split("@")[0].replace("agent", "")):
                self.agentsSet.append("agent{}@{}".format(cnt, self.get("server")))
        
        templateInit = Template()
        templateInit.body = "Start"

        templateInform = Template()
        templateInform.set_metadata("performative", "inform")

        self.add_behaviour(self.ReceiveOffers(), templateInform)
        self.add_behaviour(self.ReceiveInit(), templateInit)

        
    class sendMessageBehaviour(OneShotBehaviour):
        """Send one inform message to a random peer."""

        async def run(self):
            """Construct and send the inform payload."""
            
            tojid = self.agent.rng.choice(self.agent.agentsSet)
            msg = Message( to=tojid, sender=self.agent.name)
            msg.set_metadata("performative", "inform")
            msg.set_metadata("reply_with", "rw-" + str(uuid.uuid4()))
            msg.set_metadata("conversation_id", "cid-" + str(uuid.uuid4()))

            msg.body = str(''.join(self.agent.rng.choices(string.ascii_letters + string.digits, k=self.agent.get("content-size"))))
            
            logMessage(msg, "S")

            await self.send(msg)

    class ReceiveOffers(CyclicBehaviour):
        """Log incoming inform messages."""

        async def run(self):
            """Receive and log an inform message."""
            msg = await self.receive(15)
            if msg:
                logMessage(msg, "R")
    
    class ReceiveInit(CyclicBehaviour):
        """Start the periodic workload after initialization."""

        async def run(self):
            """Accept the first start message once."""
            msg = await self.receive(30)
            if msg and not self.agent.started_workload:
                self.agent.started_workload = True
                logMessage(msg, "R")
                self.agent.add_behaviour(self.agent.SendTickerBehaviour(period=self.agent.period))

    class SendTickerBehaviour(PeriodicBehaviour):
        """Dispatch inform messages at the configured period."""

        async def run(self):
            """Send one inform message until the repetition limit is reached."""
            if self.agent.repetitions <= 0:
                self.kill()
                return

            self.agent.repetitions -= 1
            self.agent.add_behaviour(self.agent.sendMessageBehaviour())

            if self.agent.repetitions <= 0:
                self.kill()
    
