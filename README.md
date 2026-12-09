# simple-tcp-state-machine

Track one TCP connection through SYN, ESTABLISHED, FIN-WAIT, and TIME-WAIT
as a sequence of sent and received segment events.

```python
from simple_tcp_state_machine import Event, Segment, State, StateMachine

sm = StateMachine()
assert sm.state is State.SYN

sm.apply(Event.RECV, Segment(syn=True))
assert sm.state is State.ESTABLISHED

sm.apply(Event.SEND, Segment(fin=True))
assert sm.state is State.FIN_WAIT

sm.apply(Event.RECV, Segment(fin=True))
assert sm.state is State.TIME_WAIT
```

## Why this exists

Full TCP implementations are large because they must handle retransmission,
sequence arithmetic, window management, and simultaneous open/close.  When
you are testing a protocol parser or a connection tracker, you often want
just the state transitions, expressed as data rather than as a socket.
This library is that slice: a four-state machine whose inputs are plain
booleans.  The trade-off is that it is not a TCP implementation -- it will
reject any segment it does not explicitly model, including a bare SYN
without the handshake's second half.

## The awkward edge

A received SYN in the SYN state is treated as a SYN+ACK and moves straight
to ESTABLISHED.  This model does not implement simultaneous open, so a
segment that carries only SYN (no ACK) is indistinguishable from a
SYN+ACK and is accepted.  If you need to distinguish them, inspect the
segment before handing it to `apply`.

## API

- `State` -- enum: `SYN`, `ESTABLISHED`, `FIN_WAIT`, `TIME_WAIT`.
- `Event` -- enum: `SEND`, `RECV`.
- `Segment` -- frozen dataclass with boolean `syn` and `fin` fields.
- `StateMachine(initial=State.SYN)` -- the machine.  `.state` is the
  current `State`; `.apply(event, segment)` returns the new state and
  raises `TransitionError` on an invalid event, leaving the state
  unchanged.
- `TransitionError` -- `ValueError` subclass carrying `.state`, `.event`,
  and `.segment`.
- `make_segment(syn=False, fin=False)` -- convenience constructor.
