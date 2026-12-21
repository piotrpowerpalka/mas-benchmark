"""SPADE agent implementation for the CFP workload."""

from spade.agent import Agent
from spade.behaviour import OneShotBehaviour, CyclicBehaviour, PeriodicBehaviour
from spade.message import Message
from spade.template import Template, ANDTemplate, ORTemplate
from tools import *
import random
import string
import time
import uuid
import datetime


class cfpAgent(Agent):
    """Run a call-for-proposals exchange with a sampled agent group."""

    async def setup(self):
        """Initialize deterministic workload state and message handlers."""
        self.rng = random.Random(self.get("seed") * 1_000_003 + int(self.name.split("@")[0].replace("agent", "")))
        self.started_workload = False
        
        self.auctions = {}

        self.repetitions = self.get("repetitions-num")
        self.period = self.get("period") / 1000
        self.groupsize = self.get("groupsize")

        self.agentsSet = []
        for cnt in range(0, self.get("numagents")):
            if cnt != int(self.name.split("@")[0].replace("agent", "")):
                self.agentsSet.append("agent{}@{}".format(cnt, self.get("server")))

        templateInit = Template()
        templateInit.body = "Start"

        templateCFP = Template()
        templateCFP.set_metadata("performative", "CFP")

        templatePropose = Template()
        templatePropose.set_metadata("performative", "propose")
        
        templateRefuse = Template()
        templateRefuse.set_metadata("performative", "refuse")

        templateAccept = Template()
        templateAccept.set_metadata("performative", "accept-proposal")

        templateReject = Template()
        templateReject.set_metadata("performative", "reject-proposal")

        templateCombMess = ORTemplate(templateCFP, ORTemplate(templateAccept, templateReject))
        templateCombOffers = ORTemplate(templatePropose, templateRefuse)

        self.add_behaviour(self.ReceiveMessage(), templateCombMess)
        self.add_behaviour(self.ReceiveOffers(), templateCombOffers)
        self.add_behaviour(self.ReceiveInit(), templateInit)
        
    class ReceiveOffers(CyclicBehaviour):
        """Collect and resolve proposals for each active CFP conversation."""

        async def run(self):
            """Record one response and resolve the CFP after all replies arrive."""
            msg = await self.receive(timeout=1) 
            if msg:     
                logMessage(msg, "R")
                
                cid = msg.get_metadata("conversation_id")
                state = self.agent.auctions.get(cid)
                sender = str(msg.sender).split("/")[0]
                if state is None or sender not in state["participants"] or sender in state["responses"]:
                    return
                state["responses"][sender] = msg
                if len(state["responses"]) != len(state["participants"]):
                    return
                del self.agent.auctions[cid]
                offers = [m for m in state["responses"].values() if m.get_metadata("performative") == "propose"]
                winner = self.agent.rng.choice(offers) if offers else None
                for offer in offers:
                    reply = offer.make_reply()
                    reply.set_metadata("conversation_id", cid)
                    reply.set_metadata("performative", "accept-proposal" if offer is winner else "reject-proposal")
                    reply.set_metadata("reply_with", "rw-" + str(uuid.uuid4()))
                    reply.body = ''.join(self.agent.rng.choices(string.ascii_letters + string.digits, k=self.agent.get("content-size")))
                    logMessage(reply, "S")
                    await self.send(reply)

    class sendMessageBehaviour(OneShotBehaviour):
        """Send a CFP to a sampled group of agents."""

        async def run(self):
            """Start one CFP conversation."""
            agGrp = self.agent.rng.sample(self.agent.agentsSet, self.agent.groupsize)   
            cid = "cid-" + str(uuid.uuid4())
            self.agent.auctions[cid] = {"participants": set(agGrp), "responses": {}}

            for g in agGrp:
                tojid = g
                msg = Message(to=tojid, sender=self.agent.name)
                msg.set_metadata("performative", "CFP")
                msg.set_metadata("reply_with", "rw-" + str(uuid.uuid4()))
                msg.set_metadata("conversation_id", cid)
                msg.body = str(''.join(self.agent.rng.choices(string.ascii_letters + string.digits, k=self.agent.get("content-size"))))
                logMessage(msg, "S")
                await self.send(msg)

    class ReceiveMessage(CyclicBehaviour):
        """Handle CFP requests and proposal decisions."""

        async def run(self):
            """Propose or refuse an incoming CFP."""
            msg = await self.receive(timeout=1)  
            if msg:
                logMessage(msg, "R")
                
                if msg.get_metadata("performative") == "CFP":
                    rplymsg = msg.make_reply()
                    rplymsg.set_metadata("conversation_id", msg.get_metadata("conversation_id"))
                    # The workload proposes with 90% probability and otherwise refuses.
                    if self.agent.rng.random() <= 0.9:
                        rplymsg.set_metadata("performative", "propose")
                    else:
                        rplymsg.set_metadata("performative", "refuse")

                    rplymsg.set_metadata("reply_with", "rw-" + str(uuid.uuid4()))
                    rplymsg.body = str(''.join(self.agent.rng.choices(string.ascii_letters + string.digits, k=self.agent.get("content-size"))))
                    logMessage(rplymsg, "S")    
                    await self.send(rplymsg)
    
    
    class ReceiveInit(CyclicBehaviour):
        """Start the periodic workload after initialization."""

        async def run(self):
            """Accept the first start message once."""
            msg = await self.receive(timeout=1)  
            if msg and not self.agent.started_workload:
                self.agent.started_workload = True
                logMessage(msg, "R")
                self.agent.add_behaviour(self.agent.SendTickerBehaviour(period=self.agent.period))

    class SendTickerBehaviour(PeriodicBehaviour):
        """Dispatch CFP conversations at the configured period."""

        async def run(self):
            """Send one CFP until the repetition limit is reached."""
            if self.agent.repetitions <= 0:
                self.kill()
                return

            self.agent.repetitions -= 1
            self.agent.add_behaviour(self.agent.sendMessageBehaviour())

            if self.agent.repetitions <= 0:
                self.kill()
    
