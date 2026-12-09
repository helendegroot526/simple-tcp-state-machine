"""Public API for simple-tcp-state-machine.

Only the names re-exported here are considered stable.  The state machine
lives in :mod:`simple_tcp_state_machine.core`.
"""

from .core import (
    StateMachine,
    State,
    Event,
    Segment,
    TransitionError,
)

__all__ = [
    "StateMachine",
    "State",
    "Event",
    "Segment",
    "TransitionError",
]
