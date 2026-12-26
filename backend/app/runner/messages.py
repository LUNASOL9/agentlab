from typing import Any, Literal

from pydantic import BaseModel


# LLM이 "이 도구를 이렇게 불러 줘"라고 할 때의 모양이에요.
# 예: ToolCall(name="calculator", arguments={"expression": "2 + 3"})
class ToolCall(BaseModel):
    # 부를 도구의 이름이에요.
    name: str
    # 도구에 넘길 값이에요. 이름 → 값 사전이에요. (Java의 Map<String, Object>)
    # Any: 어떤 타입이든 된다는 뜻이에요. (Java의 Object)
    arguments: dict[str, Any]


# 대화 속 말 하나예요. 대화 기록은 Message의 목록(list[Message])이에요.
class Message(BaseModel):
    # 누가 한 말인지예요. Literal[...]: 적어 둔 글자만 쓸 수 있어요. (Java의 enum과 비슷)
    # system: 에이전트 설정, user: 사용자, assistant: LLM, tool: 도구 실행 결과
    role: Literal["system", "user", "assistant", "tool"]
    # 말의 내용이에요. 도구를 부르는 말에는 내용이 없어서 기본값이 빈 글자예요.
    content: str = ""
    # LLM이 도구를 부를 때만 들어 있어요. 그 밖에는 None이에요.
    tool_call: ToolCall | None = None
