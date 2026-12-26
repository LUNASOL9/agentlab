from abc import ABC, abstractmethod

from app.runner.messages import Message, ToolCall
from app.runner.tools import Tool


# 모든 LLM이 지켜야 할 약속(인터페이스)이에요. Java의 interface와 같아요.
# ABC: 추상 클래스예요. LLMClient()처럼 바로 객체를 만들 수는 없어요.
class LLMClient(ABC):
    # @abstractmethod: 자식 클래스가 꼭 만들어야 하는 메서드예요.
    # 대화 기록과 도구 목록을 받아서, LLM이 다음에 할 말 하나를 돌려줘요.
    # self: 객체 자신이에요. (Java의 this) / ...: 몸통이 없다는 표시예요.
    @abstractmethod
    def chat(self, messages: list[Message], tools: list[Tool]) -> Message: ...


# 진짜 LLM 대신 쓰는 가짜 LLM이에요. 정해 둔 규칙대로만 대답해요.
# 네트워크도 돈도 안 들고, 늘 같은 대답을 해서 테스트하기 좋아요.
# 클래스 이름 뒤 괄호에는 부모 클래스를 적어요. Java의 implements와 같아요.
class MockLLM(LLMClient):
    def chat(self, messages: list[Message], tools: list[Tool]) -> Message:
        # 대화 기록의 마지막 말을 봐요. 번호를 음수로 쓰면 뒤에서부터 세요.
        last = messages[-1]

        # 규칙 ①: 방금 도구 결과를 받았으면, 그 결과로 최종 답을 해요.
        if last.role == "tool":
            return Message(role="assistant", content=f"결과: {last.content}")

        # 규칙 ②: "계산:"으로 시작하면 계산기 도구를 불러요. (계산기가 목록에 있을 때만)
        tool_names = [tool.name for tool in tools]
        if last.content.startswith("계산:") and "calculator" in tool_names:
            # removeprefix: 앞의 "계산:"을 떼요. strip: 앞뒤 공백을 지워요.
            expression = last.content.removeprefix("계산:").strip()
            call = ToolCall(name="calculator", arguments={"expression": expression})
            return Message(role="assistant", tool_call=call)

        if last.content.startswith("글자 수:") and "count_chars" in tool_names:
            text = last.content.removeprefix("글자 수:").strip()
            call = ToolCall(name="count_chars", arguments={"text": text})
            return Message(role="assistant", tool_call=call)

        # 규칙 ③: 그 밖에는 받은 말을 그대로 따라 해요.
        return Message(role="assistant", content=f"(mock) {last.content}")


# 늘 계산기만 부르는 가짜 LLM이에요. 최종 답을 하지 않아요.
class AlwaysCalculateLLM(LLMClient):
    def chat(self, messages: list[Message], tools: list[Tool]) -> Message:
        call = ToolCall(name="calculator", arguments={"expression": "2 + 3"})
        return Message(role="assistant", tool_call=call)
