from app.runner.llm import LLMClient, MockLLM
from app.runner.loop import run_agent
from app.runner.messages import Message, ToolCall
from app.runner.tools import TOOLS, Tool

PROMPT = "You are a helpful assistant."


def test_calculation_takes_two_steps() -> None:
    result = run_agent(MockLLM(), PROMPT, "계산: (2 + 3) * 4", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "결과: 20"
    # 스텝 1: 계산기를 불러요. 스텝 2: 계산 결과로 최종 답을 해요.
    # len(목록): 목록의 개수예요. (Java의 list.size())
    assert len(result.steps) == 2
    assert result.steps[0].tool_result == "20"


def test_plain_message_takes_one_step() -> None:
    result = run_agent(MockLLM(), PROMPT, "안녕", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "(mock) 안녕"
    assert len(result.steps) == 1


def test_division_by_zero() -> None:
    result = run_agent(MockLLM(), PROMPT, "계산: 1 / 0", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "결과: error: division by zero"
    assert len(result.steps) == 2
    assert result.steps[0].tool_result == "error: division by zero"


def test_stops_at_max_steps() -> None:
    # 스텝을 1번만 허락하면, 계산기를 부른 다음 최종 답을 할 기회가 없어요.
    result = run_agent(MockLLM(), PROMPT, "계산: 1 + 1", max_steps=1, tools=TOOLS)

    assert result.status == "max_steps_exceeded"
    assert result.output is None
    assert len(result.steps) == 1


def test_rejects_long_expression() -> None:
    long_expression = "1" + " + 1" * 100  # 길이가 100을 초과하는 식
    result = run_agent(MockLLM(), PROMPT, f"계산: {long_expression}", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "결과: error: expression is too long"
    assert len(result.steps) == 2
    assert result.steps[0].tool_result == "error: expression is too long"


def test_count_chars() -> None:
    result = run_agent(MockLLM(), PROMPT, "글자 수: 안녕하세요", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "결과: 5"
    assert len(result.steps) == 2
    assert result.steps[0].tool_result == "5"


# 늘 계산기만 부르는 가짜 LLM이에요. 최종 답을 하지 않아요.
class AlwaysCalculateLLM(LLMClient):
    def chat(self, messages: list[Message], tools: list[Tool]) -> Message:
        call = ToolCall(name="calculator", arguments={"expression": "2 + 3"})
        return Message(role="assistant", tool_call=call)


def test_stops_llm_that_never_answers() -> None:
    result = run_agent(AlwaysCalculateLLM(), PROMPT, "안녕", max_steps=3, tools=TOOLS)

    assert result.status == "max_steps_exceeded"
    assert len(result.steps) == 3
