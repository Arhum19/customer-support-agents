from support_agents.monitor import summarise


def test_summary_counts_handoffs_and_reasons():
    trace = {"handoff": False, "seconds": 2.0, "reasons": [], "sections": ["shipping/delivery_times"]}
    angry = {"handoff": True, "seconds": 5.0, "reasons": ["anger level 5 of 5"], "sections": []}
    result = summarise([trace, trace, trace, angry])
    assert result["messages"] == 4 and result["handoff_rate"] == 0.25
    assert result["handoff_reasons"] == {"anger level 5 of 5": 1} and result["seconds_slowest"] == 5.0
    assert summarise([]) == {"messages": 0}
