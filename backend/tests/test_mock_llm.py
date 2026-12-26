from app.runner.llm import MockLLM
from app.runner.messages import Message
from app.runner.tools import TOOLS


def test_calls_calculator() -> None:
    messages = [Message(role="user", content="계산: 2 + 3")]

    reply = MockLLM().chat(messages, TOOLS)

    # is not None: 값이 들어 있는지 확인해요. (Java의 != null)
    assert reply.tool_call is not None
    assert reply.tool_call.name == "calculator"
    assert reply.tool_call.arguments == {"expression": "2 + 3"}


def test_answers_with_tool_result() -> None:
    messages = [
        Message(role="user", content="계산: 2 + 3"),
        Message(role="tool", content="5"),
    ]

    reply = MockLLM().chat(messages, TOOLS)

    assert reply.content == "결과: 5"
    assert reply.tool_call is None


def test_echoes_other_messages() -> None:
    messages = [Message(role="user", content="안녕")]

    reply = MockLLM().chat(messages, TOOLS)

    assert reply.content == "(mock) 안녕"


def test_no_calculator_no_tool_call() -> None:
    # 도구 목록이 비어 있으면, "계산:"으로 시작해도 도구를 부르지 않고 따라 해요.
    messages = [Message(role="user", content="계산: 2 + 3")]

    reply = MockLLM().chat(messages, [])

    assert reply.tool_call is None
    assert reply.content == "(mock) 계산: 2 + 3"
