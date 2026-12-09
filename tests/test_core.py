import unittest

from simple_tcp_state_machine import (
    Event,
    Segment,
    State,
    StateMachine,
    TransitionError,
)
from simple_tcp_state_machine.core import make_segment


class StateMachineTests(unittest.TestCase):
    def test_starts_in_syn(self):
        sm = StateMachine()
        self.assertIs(sm.state, State.SYN)

    def test_received_syn_moves_to_established(self):
        sm = StateMachine()
        result = sm.apply(Event.RECV, Segment(syn=True))
        self.assertIs(result, State.ESTABLISHED)
        self.assertIs(sm.state, State.ESTABLISHED)

    def test_sent_syn_is_rejected_in_syn(self):
        sm = StateMachine()
        with self.assertRaises(TransitionError) as ctx:
            sm.apply(Event.SEND, Segment(syn=True))
        self.assertIs(ctx.exception.state, State.SYN)
        self.assertIs(ctx.exception.event, Event.SEND)
        self.assertTrue(ctx.exception.segment.syn)
        # State must be unchanged after a failed transition.
        self.assertIs(sm.state, State.SYN)

    def test_received_data_in_syn_is_rejected(self):
        sm = StateMachine()
        with self.assertRaises(TransitionError):
            sm.apply(Event.RECV, Segment())
        self.assertIs(sm.state, State.SYN)

    def test_sent_fin_moves_established_to_fin_wait(self):
        sm = StateMachine()
        sm.apply(Event.RECV, Segment(syn=True))
        result = sm.apply(Event.SEND, Segment(fin=True))
        self.assertIs(result, State.FIN_WAIT)

    def test_received_fin_moves_fin_wait_to_time_wait(self):
        sm = StateMachine()
        sm.apply(Event.RECV, Segment(syn=True))
        sm.apply(Event.SEND, Segment(fin=True))
        result = sm.apply(Event.RECV, Segment(fin=True))
        self.assertIs(result, State.TIME_WAIT)

    def test_time_wait_is_terminal(self):
        sm = StateMachine()
        sm.apply(Event.RECV, Segment(syn=True))
        sm.apply(Event.SEND, Segment(fin=True))
        sm.apply(Event.RECV, Segment(fin=True))
        with self.assertRaises(TransitionError):
            sm.apply(Event.RECV, Segment(fin=True))
        self.assertIs(sm.state, State.TIME_WAIT)

    def test_received_fin_in_established_is_rejected(self):
        # The model only allows a local FIN to leave ESTABLISHED; a
        # simultaneous close is out of scope and must error.
        sm = StateMachine()
        sm.apply(Event.RECV, Segment(syn=True))
        with self.assertRaises(TransitionError):
            sm.apply(Event.RECV, Segment(fin=True))
        self.assertIs(sm.state, State.ESTABLISHED)

    def test_sent_fin_in_fin_wait_is_rejected(self):
        sm = StateMachine()
        sm.apply(Event.RECV, Segment(syn=True))
        sm.apply(Event.SEND, Segment(fin=True))
        with self.assertRaises(TransitionError):
            sm.apply(Event.SEND, Segment(fin=True))
        self.assertIs(sm.state, State.FIN_WAIT)

    def test_initial_state_can_be_overridden(self):
        sm = StateMachine(initial=State.ESTABLISHED)
        result = sm.apply(Event.SEND, Segment(fin=True))
        self.assertIs(result, State.FIN_WAIT)

    def test_make_segment_helper_matches_dataclass(self):
        self.assertEqual(make_segment(syn=True), Segment(syn=True))
        self.assertEqual(make_segment(fin=True), Segment(fin=True))
        self.assertEqual(make_segment(), Segment())

    def test_equality_and_hash(self):
        a = StateMachine()
        b = StateMachine()
        self.assertEqual(a, b)
        self.assertEqual(hash(a), hash(b))
        a.apply(Event.RECV, Segment(syn=True))
        self.assertNotEqual(a, b)
        self.assertNotEqual(a, State.SYN)


if __name__ == "__main__":
    unittest.main()
