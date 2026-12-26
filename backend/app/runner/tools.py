from collections.abc import Callable

from pydantic import BaseModel

from app.runner.calculator import calculate
from app.runner.messages import ToolCall


# LLM이 부를 수 있는 도구 하나예요.
class Tool(BaseModel):
    # LLM이 도구를 부를 때 쓰는 이름이에요.
    name: str
    # 도구가 하는 일을 LLM에게 알려 주는 설명이에요. 5단계의 진짜 LLM이 읽어요.
    description: str
    # 실제로 일을 하는 Python 함수예요.
    # Callable[..., str]: 인자는 무엇이든 받고, 글자를 돌려주는 함수라는 뜻이에요.
    function: Callable[..., str]


def count_chars(text: str) -> str:
    """문자열의 길이를 계산하는 도구 함수"""
    return str(len(text))


# 지금 쓸 수 있는 도구 목록이에요. 새 도구를 만들면 여기에 넣어요.
TOOLS = [
    Tool(
        name="calculator",
        description="사칙연산 식을 계산해요. 예: (2 + 3) * 4",
        function=calculate,
    ),
    Tool(
        name="count_chars",
        description="글자 수를 세요. 예: hello → 5",
        function=count_chars,
    ),
]


# LLM이 부른 도구를 찾아서 실행하고, 결과를 글자로 돌려줘요.
def run_tool(tools: list[Tool], call: ToolCall) -> str:
    for tool in tools:
        if tool.name == call.name:
            try:
                # **사전: 사전을 "이름=값" 인자로 풀어서 넘겨요.
                # {"expression": "2 + 3"} → calculate(expression="2 + 3")
                return tool.function(**call.arguments)
            except Exception as e:
                # 도구가 실패해도 루프는 멈추지 않아요.
                # 에러를 결과로 돌려주면, LLM이 그걸 보고 다음에 할 일을 정해요.
                return f"error: {e}"
    # 목록에 없는 도구를 불렀어요. 이것도 결과로 알려 줘요.
    return f"error: unknown tool: {call.name}"
