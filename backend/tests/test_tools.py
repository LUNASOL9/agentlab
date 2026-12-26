from app.runner.messages import ToolCall
from app.runner.tools import TOOLS, run_tool


def test_runs_calculator() -> None:
    call = ToolCall(name="calculator", arguments={"expression": "2 + 3"})

    assert run_tool(TOOLS, call) == "5"


def test_tool_error_becomes_result() -> None:
    # 0으로 나누면 계산기는 예외를 던지지만, run_tool은 에러 글자로 바꿔서 돌려줘요.
    call = ToolCall(name="calculator", arguments={"expression": "1 / 0"})

    assert run_tool(TOOLS, call) == "error: division by zero"


def test_unknown_tool() -> None:
    call = ToolCall(name="weather", arguments={})

    assert run_tool(TOOLS, call) == "error: unknown tool: weather"


def test_wrong_argument_name() -> None:
    # 인자 이름이 틀리면(expression이 아니라 expr) 함수를 부를 때 TypeError가 나요.
    call = ToolCall(name="calculator", arguments={"expr": "1 + 1"})

    # startswith: 이 글자로 시작하면 True예요. 에러 문구가 길어서 앞부분만 확인해요.
    assert run_tool(TOOLS, call).startswith("error:")
