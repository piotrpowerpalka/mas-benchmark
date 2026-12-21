"""Configure and run the SPADE benchmark."""

import spade
import sys
from spade.agent import Agent
from spade.behaviour import PeriodicBehaviour
from spade.behaviour import OneShotBehaviour
import time
from informAgent import *
from queryAgent import *
from initAgent import *
from cfpAgent import *
from tools import *
import traceback
import argparse
import asyncio
import random
import os
from pathlib import Path

parser = argparse.ArgumentParser(description="Multi-agent benchmark")
parser.add_argument("-s", "--server", type=str, help="Server hostname", default="serverhello")
parser.add_argument(
    "--insecure-tls",
    action="store_true",
    help="Disable certificate verification for local Tigase tests",
)
parser.add_argument("-n", "--numagents", type=int, help="Total number of agents", default=10)
parser.add_argument("-f", "--fromag", type=int, help="Starting agent number on this docker", default=0)
parser.add_argument("-t", "--toag", type=int, help="Ending agent number on this docker", default=9)
parser.add_argument("-g", "--groupsize", type=int, help="Size of group of agents (only for cfp|negotiation)", default=3)
parser.add_argument("-c", "--communication-type", type=str, help="Type of communication [inform|query|cfp|negotiation]", default="inform")
parser.add_argument("-x", "--content-size", type=int, help="Size of content [bytes]", default="1024")
parser.add_argument("-r", "--repetitions-num", type=int, help="Number of repetitions", default="10")
parser.add_argument("-i", "--initag", type=int, help="Run the initAgent", default=0)
parser.add_argument("-e", "--seed", type=int, help="Random seed for reproducibility", default=213742189290)
parser.add_argument("--period", type=int, help="Agent send period in milliseconds", default=100)
args = parser.parse_args()
if args.period <= 0:
    parser.error("--period must be positive")
agent_password = os.environ.get("SPADE_AGENT_PASSWORD")
if not agent_password:
    parser.error("Set SPADE_AGENT_PASSWORD in the local test environment")


async def main():
    """Initialize agents, wait for readiness, and run the benchmark."""
    agarr = []

    config = {}
    config["numagents"] = args.numagents
    config["server"] = args.server
    config["password"] = agent_password
    config["fromag"] = args.fromag
    config["toag"] = args.toag
    config["initag"] = args.initag
    config["communication-type"] = args.communication_type
    config["content-size"] = args.content_size
    config["repetitions-num"] = args.repetitions_num
    config["groupsize"] = args.groupsize
    config["seed"] = args.seed
    config["period"] = args.period

    random.seed(config["seed"])

    for cnt in range(config["fromag"], config["toag"] + 1):
        aname = "agent{}@{}".format(cnt, config["server"])
        logInitMessage("initializing", aname)
                
        
        if config["communication-type"] == "inform":
            agnt = informAgent(
                aname, config["password"], verify_security=not args.insecure_tls
            )
            agnt.set("server", config["server"])
            agnt.set("fromag", config["fromag"])
            agnt.set("toag", config["toag"])
            agnt.set("numagents", config["numagents"])
            agnt.set("content-size", config["content-size"])
            agnt.set("repetitions-num", config["repetitions-num"])
            agnt.set("seed", config["seed"])
            agnt.set("period", config["period"])

            agarr.append(agnt)

        if config["communication-type"] == "query":
            agnt = queryAgent(
                aname, config["password"], verify_security=not args.insecure_tls
            )
            agnt.set("server", config["server"])
            agnt.set("fromag", config["fromag"])
            agnt.set("toag", config["toag"])
            agnt.set("numagents", config["numagents"])
            agnt.set("content-size", config["content-size"])
            agnt.set("repetitions-num", config["repetitions-num"])
            agnt.set("seed", config["seed"])
            agnt.set("period", config["period"])

            agarr.append(agnt)

        if config["communication-type"] == "cfp":
            agnt = cfpAgent(
                aname, config["password"], verify_security=not args.insecure_tls
            )
            agnt.set("server", config["server"])
            agnt.set("fromag", config["fromag"])
            agnt.set("toag", config["toag"])
            agnt.set("groupsize", config["groupsize"])
            agnt.set("numagents", config["numagents"])
            agnt.set("content-size", config["content-size"])
            agnt.set("repetitions-num", config["repetitions-num"])
            agnt.set("seed", config["seed"])
            agnt.set("period", config["period"])

            agarr.append(agnt)

    if config["initag"] == 1:
        initag = initAgent(
            "agent-init@{}".format(config["server"]),
            config["password"],
            verify_security=not args.insecure_tls,
        )
        initag.set("server", config["server"])
        initag.set("fromag", config["fromag"])
        initag.set("toag", config["toag"])
        initag.set("numagents", config["numagents"])
        initag.set("seed", config["seed"])
        logInitMessage("initializing", initag.jid)
                

    readiness = Path(os.environ.get("MAS_READY_DIR", "/tmp/mas-ready"))
    readiness.mkdir(parents=True, exist_ok=True)
    for ag in agarr:
        for attempt in range(5):
            try:
                if not ag.is_alive():
                    logInitMessage("running", ag.jid)
                    await ag.start(auto_register=True)
                break
            except Exception:
                if attempt == 4:
                    raise
                await asyncio.sleep(5)
        (readiness / str(ag.jid).split("@")[0]).touch()
        logInitMessage("ready", ag.jid)
    if config["initag"] == 1:
        deadline = time.monotonic() + float(os.environ.get("MAS_INIT_TIMEOUT", "600"))
        while not all((readiness / f"agent{i}").exists() for i in range(config["numagents"])):
            if time.monotonic() >= deadline:
                raise TimeoutError("INIT_FAILED: readiness barrier timed out")
            await asyncio.sleep(0.5)
        logInitMessage("running", initag.jid)
        await initag.start(auto_register=True)

    while any(ag.is_alive() for ag in agarr):
        await asyncio.sleep(1)

if __name__ == "__main__":
    print("Starting...")
    spade.run(main())
