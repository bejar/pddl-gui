from pddl_gui.pddl.ff_output import parse_ff_output

SOLVED = """ff: found legal plan as follows

step    0: (pick-up b1)
        1: (stack b1 b2)
        2: (PICK-UP B2)

time spent: 0.01 seconds
"""

UNSOLVED = """ff: goal can be simplified to FALSE. No plan will solve it
"""

FAILED = """ff: no plan found
"""

METRIC = """Metric-FF: found legal plan as follows

step    0: PICK BALL1 ROOMA RIGHT
        1: MOVE ROOMA ROOMB
        2: DROP BALL1 ROOMB RIGHT

time spent: 0.03 seconds

plan cost: 7
"""


def test_parses_solved_plan():
    result = parse_ff_output(SOLVED)
    assert result.solved
    assert len(result.steps) == 3
    assert result.steps[0].action == "pick-up"
    assert result.steps[0].arguments == ["b1"]
    assert result.steps[2].action == "PICK-UP"
    assert result.steps[2].arguments == ["B2"]
    assert result.time_spent == 0.01
    assert result.plan_length == 3


def test_parses_unsolved_output():
    result = parse_ff_output(UNSOLVED)
    assert not result.solved
    assert result.steps == []
    assert any("no plan" in message.lower() or "simplified" in message.lower() for message in result.messages)


def test_parses_failed_output():
    result = parse_ff_output(FAILED)
    assert not result.solved
    assert result.messages


def test_step_without_parentheses():
    result = parse_ff_output("step 0: MOVE A B\n")
    assert result.solved
    assert result.steps[0].action == "MOVE"
    assert result.steps[0].arguments == ["A", "B"]


def test_parses_metric_ff_output():
    result = parse_ff_output(METRIC)
    assert result.solved
    assert len(result.steps) == 3
    assert result.steps[1].action == "MOVE"
    assert result.steps[1].arguments == ["ROOMA", "ROOMB"]
    assert result.cost == 7.0
    assert "**Cost:** 7" in result.to_markdown()


def test_to_dict_and_markdown():
    result = parse_ff_output(SOLVED)
    data = result.to_dict()
    assert data["solved"] is True
    assert len(data["steps"]) == 3
    markdown = result.to_markdown()
    assert "| Step | Action | Arguments |" in markdown
    assert "pick-up" in markdown
    assert "0.01" in markdown
