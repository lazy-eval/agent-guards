from agent_guards.caps import Caps, Completed, Parked, Usage, step


def test_a_cap_parks_with_state_and_reason():
    caps, usage, state, out = Caps(steps=3), Usage(), [], None
    while out is None:
        state.append(len(state))
        usage = usage.add(tokens=10)
        out = step(state, usage, caps, done=False)
    assert isinstance(out, Parked) and out.state == [0, 1, 2] and out.reasons == ("steps 3/3",)


def test_done_before_the_cap_completes():
    assert isinstance(step("s", Usage(steps=1), Caps(steps=3), done=True), Completed)


def test_cost_cap():
    out = step("s", Usage().add(cost=2.5), Caps(cost=2.0), done=False)
    assert isinstance(out, Parked) and "cost" in out.reasons[0]
