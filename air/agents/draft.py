""" in supervisor
    def extract_trace(messages: list[BaseMessage]) -> list[AgentStepTrace]:
    "Convert LangGraph messages into a clean, readable trace."
    trace: list[AgentStepTrace] = []
    for msg in messages:
        speaker = getattr(msg, "name", None) or msg.type
        content = str(msg.content).strip()
        tool_calls = getattr(msg, "tool_calls", None) or []

        if tool_calls:
            call_desc = ", ".join(f"{tc['name']}({tc.get('args', {})})" for tc in tool_calls)
            trace.append(AgentStepTrace(speaker=speaker, step_type="tool", content=call_desc))
        elif content:
            step_type = "tool" if msg.type == "tool" else "reasoning"
            trace.append(AgentStepTrace(speaker=speaker, step_type=step_type, content=content))
    return trace
    """