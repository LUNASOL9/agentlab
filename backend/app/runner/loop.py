import sys
from typing import Literal

from pydantic import BaseModel

from app.runner.llm import LLMClient, MockLLM
from app.runner.messages import Message
from app.runner.tools import TOOLS, Tool, run_tool


# 루프 한 바퀴의 기록이에요. LLM에게 한 번 물어본 것이 스텝 하나예요.
class Step(BaseModel):
    # 몇 번째 스텝인지예요. 1부터 세요.
    number: int
    # 이번 스텝에서 LLM이 한 말이에요. 도구 호출이거나 최종 답이에요.
    reply: Message
    # 도구를 불렀으면 그 결과예요. 최종 답 스텝에는 없어요.
    tool_result: str | None = None


# 실행 한 번의 결과예요.
class RunResult(BaseModel):
    # completed: 최종 답이 나왔어요. max_steps_exceeded: 스텝을 다 써도 답이 없어요.
    status: Literal["completed", "max_steps_exceeded"]
    # 최종 답이에요. 답이 안 나왔으면 None이에요.
    output: str | None
    steps: list[Step]


# 에이전트 실행 루프예요.
# LLM에게 묻기 → 도구를 부르면 실행하고 결과를 알려 주기 → 다시 묻기를 반복해요.
# 최종 답이 나오면 끝나요. 단, max_steps 번까지만 해요. (무한 반복 방지)
def run_agent(
    llm: LLMClient,
    system_prompt: str,
    user_input: str,
    max_steps: int,
    tools: list[Tool],
) -> RunResult:
    # 대화 기록이에요. LLM은 매번 이 기록 전체를 보고 다음 말을 정해요.
    messages = [
        Message(role="system", content=system_prompt),
        Message(role="user", content=user_input),
    ]
    steps: list[Step] = []

    # range(1, n): 1부터 n-1까지예요. 끝 숫자 n은 안 들어가요.
    # (Java의 for (int number = 1; number < n; number++))
    for number in range(1, max_steps + 1):
        reply = llm.chat(messages, tools)
        messages.append(reply)

        # 도구를 부르지 않았으면 최종 답이에요. 여기서 끝나요.
        if reply.tool_call is None:
            steps.append(Step(number=number, reply=reply))
            return RunResult(status="completed", output=reply.content, steps=steps)

        # 도구를 불렀으면 실행하고, 결과를 대화 기록에 넣어요.
        # 다음 바퀴에서 LLM이 이 결과를 보고 대답해요.
        result = run_tool(tools, reply.tool_call)
        messages.append(Message(role="tool", content=result))
        steps.append(Step(number=number, reply=reply, tool_result=result))

    # max_steps 번을 다 돌았는데도 최종 답이 없어요.
    return RunResult(status="max_steps_exceeded", output=None, steps=steps)


# 터미널에서 바로 돌려 볼 수 있게 해요. Java의 public static void main과 같아요.
# 실행 (backend 폴더에서): uv run python -m app.runner.loop "계산: (2 + 3) * 4"
# __name__: 이 파일을 직접 실행하면 "__main__"이고, import로 부르면 모듈 이름이에요.
if __name__ == "__main__":
    # sys.argv: 터미널에서 넘긴 값 목록이에요. [0]은 파일 이름, [1]이 첫 번째 값이에요.
    result = run_agent(
        MockLLM(),
        system_prompt="You are a helpful assistant.",
        user_input=sys.argv[1],
        max_steps=5,
        tools=TOOLS,
    )
    # model_dump_json(indent=2): 결과를 줄을 나눈 JSON 글자로 바꿔요.
    print(result.model_dump_json(indent=2))
