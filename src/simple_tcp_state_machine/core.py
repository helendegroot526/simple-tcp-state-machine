"""A tiny, dependency-free TCP connection state machine.

The model is intentionally narrower than RFC 793.  It tracks exactly the
four states the brief names -- SYN, ESTABLISHED, FIN-WAIT, TIME-WAIT -- and
drives transitions from a stream of sent and received segment events.

Why a separate ``Event`` enum instead of inspecting flags on the wire?
Because the caller already knows whether a segment was sent or received;
re-deriving that from flags would duplicate information and invite bugs.
The segment payload carries the flags that actually matter for this model.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class State(Enum):
    """The four states this machine understands."""

    SYN = "SYN"
    ESTABLISHED = "ESTABLISHED"
    FIN_WAIT = "FIN-WAIT"
    TIME_WAIT = "TIME-WAIT"


class Event(Enum):
    """Direction of a segment relative to the local endpoint."""

    SEND = "SEND"
    RECV = "RECV"


@dataclass(frozen=True)
class Segment:
    """A TCP segment header, reduced to the fields this model needs.

    ``syn`` and ``fin`` are booleans because the model only cares whether
the flag is present, not about the sequence numbers that would normally
accompany them.
    """

    syn: bool = False
    fin: bool = False


class TransitionError(ValueError):
    """Raised when an event cannot be applied in the current state."""

    def __init__(self, state: State, event: Event, segment: Segment) -> None:
        self.state = state
        self.event = event
        self.segment = segment
        super().__init__(
            f"cannot apply {event.value} segment "
            f"(syn={segment.syn}, fin={segment.fin}) in state {state.value}"
        )


class StateMachine:
    """Track one TCP connection through four states.

    The machine starts in :attr:`State.SYN`.  Each call to :meth:`apply`
    consumes exactly one :class:`Segment` in one :class:`Event` direction
    and returns the new state.  Invalid events raise
    :class:`TransitionError`; the machine is left unchanged so the caller
    can decide whether to drop the segment or tear the connection down.

    The transition table is deliberately small:

    * SYN -> ESTABLISHED on a received SYN+ACK (``syn=True``).
    * ESTABLISHED -> FIN-WAIT on a sent FIN.
    * FIN-WAIT -> TIME-WAIT on a received FIN.
    * TIME-WAIT is terminal for this model.

    Anything else is an error.  In particular, a bare SYN (no ACK) is not
    enough to reach ESTABLISHED, because this model does not implement the
    simultaneous-open case.
    """

    def __init__(self, initial: State = State.SYN) -> None:
        self._state = initial

    @property
    def state(self) -> State:
        """The current state."""

        return self._state

    def apply(self, event: Event, segment: Segment) -> State:
        """Apply one segment event and return the resulting state.

        Raises :class:`TransitionError` if the event is not valid in the
        current state.  On error the state is not modified.
        """

        new_state = self._next_state(event, segment)
        self._state = new_state
        return new_state

    def _next_state(self, event: Event, segment: Segment) -> State:
        if self._state is State.SYN:
            # A received SYN is only half the handshake; we require the
            # ACK bit to be implied by the caller passing syn=True on a
            # RECV event.  Sent SYNs leave the state alone.
            if event is Event.RECV and segment.syn:
                return State.ESTABLISHED
            raise TransitionError(self._state, event, segment)

        if self._state is State.ESTABLISHED:
            if event is Event.SEND and segment.fin:
                return State.FIN_WAIT
            raise TransitionError(self._state, event, segment)

        if self._state is State.FIN_WAIT:
            if event is Event.RECV and segment.fin:
                return State.TIME_WAIT
            raise TransitionError(self._state, event, segment)

        # State.TIME_WAIT is terminal in this model.
        raise TransitionError(self._state, event, segment)

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"StateMachine(state={self._state.value!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, StateMachine):
            return NotImplemented
        return self._state is other._state

    def __hash__(self) -> int:
        return hash(self._state)


def make_segment(syn: bool = False, fin: bool = False) -> Segment:
    """Convenience constructor mirroring :class:`Segment`'s keyword args."""

    return Segment(syn=syn, fin=fin)


__all__ = [
    "StateMachine",
    "State",
    "Event",
    "Segment",
    "TransitionError",
    "make_segment",
]
