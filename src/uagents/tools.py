"""Shared payload, identifier, and logging tools for uAgents benchmarks."""

from datetime import datetime
import string
import uuid

from uagents import Model


ALPHANUMERIC = string.ascii_letters + string.digits


class BenchmarkMessage(Model):
    """Message envelope used by all uAgents benchmark workloads."""

    performative: str
    reply_with: str
    conversation_id: str
    payload: str


def seed_phrase(seed, agent_id):
    """Build a deterministic identity seed for an agent."""
    return "mas-benchmark-uagents-{}-agent-{}".format(seed, agent_id)


def new_reply_with():
    """Create a unique reply correlation identifier."""
    return "rw-{}".format(uuid.uuid4())


def new_conversation_id():
    """Create a unique conversation identifier."""
    return "cid-{}".format(uuid.uuid4())


def random_payload(rng, size):
    """Generate an alphanumeric benchmark payload of the requested size."""
    return "".join(rng.choices(ALPHANUMERIC, k=size))


def _timestamp():
    """Return a microsecond-resolution ISO timestamp."""
    return datetime.now().isoformat(timespec="microseconds")


def log_init(state, agent_name):
    """Log an initialization state for an agent."""
    print("init;{};{};{}".format(state, agent_name, _timestamp()), flush=True)


def log_message(sender, recipient, performative, reply_with, conversation_id, direction):
    """Log a message in the benchmark's CSV-like record format."""
    print(
        "{};{};{};{};{};{};{}".format(
            sender,
            recipient,
            performative,
            reply_with,
            conversation_id,
            direction,
            _timestamp(),
        ),
        flush=True,
    )
