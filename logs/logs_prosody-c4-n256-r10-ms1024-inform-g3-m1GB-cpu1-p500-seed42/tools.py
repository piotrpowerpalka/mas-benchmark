"""Logging and payload-related helpers for SPADE benchmark agents."""

from spade.message import Message
import datetime
import string

def logMessage(msg: Message, st: string):
    """Log a message in the benchmark's CSV-like record format."""
    sender = str(msg.sender).split("@")[0]
    to = str(msg.to).split("@")[0]
    print("{};{};{};{};{};{};{}".format(sender, to, msg.get_metadata("performative"), msg.get_metadata("reply_with"), msg.get_metadata("conversation_id"), st, datetime.datetime.now()), flush=True)
                
    
def logInitMessage(str: string, agentname: string):
    """Log an initialization state for an agent."""
    print("init;{};{};{}".format(str, agentname, datetime.datetime.now()), flush=True)

def logInfoMessage(str: string, agentname: string):
    """Log a benchmark information message."""
    print("info;{};{};{}".format(str, agentname, datetime.datetime.now()), flush=True)