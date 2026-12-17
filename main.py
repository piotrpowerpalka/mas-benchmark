import spade
import sys
from spade.agent import Agent
from spade.behaviour import PeriodicBehaviour
from spade.behaviour import OneShotBehaviour
import time
from testAgent import *
from initAgent import *
import traceback
import argparse
import os


DEFAULT_HOST = "serverhello"


async def main():
    print("Starting...")
    agent_password = os.environ.get("SPADE_AGENT_PASSWORD")
    if not agent_password:
        raise RuntimeError("Set SPADE_AGENT_PASSWORD before starting the test agents.")
    agarr = []

    for cnt in range(0,10):
        aname = "agent{}@{}".format(cnt, DEFAULT_HOST)
        print(f"Initalizing agent {aname}")
        agnt = testAgent(aname, agent_password, verify_security=True)
        agarr.append(agnt)    
    
    initag = initAgent(
        "initagent@{}".format(DEFAULT_HOST),
        agent_password,
        verify_security=True,
    )

    try:
        for cnt in range(0,10):
            print(f"Running agent {agarr[cnt].name}")
            await agarr[cnt].start(auto_register=True)

        print("Running init agent")        
        await initag.start(auto_register=True)
            
    except Exception as exception:
        print(traceback.format_exc()) # This line is for getting traceback.
        print(sys.exc_info()[2]) # This line is getting for the error type.            break

    while True:
        try:
            await asyncio.sleep(60)
        except:
            break

if __name__ == "__main__":
    print("Starting...")
    
    spade.run(main())
