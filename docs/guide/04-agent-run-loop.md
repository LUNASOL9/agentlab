# 4단계 (전반): 에이전트 실행 루프 (Mock LLM + 도구)

**이번 단계 목표**

- 에이전트가 일하는 방식인 **실행 루프**를 만든다: LLM에게 묻기 → 도구 실행 → 다시 묻기 → 최종 답
- 진짜 LLM 대신 **가짜 LLM(Mock)**으로 만든다. 돈과 네트워크가 안 들고, 늘 같은 대답이라 테스트하기 좋다
- 첫 번째 도구로 **안전한 계산기**를 만든다 (`eval`을 쓰면 안 되는 이유)
- 터미널에서 실행 루프를 직접 돌려 본다
- 이번에도 브랜치 → PR → 리뷰 → merge

예상 시간: 하루 1~2시간 기준 3~4일

> 이번엔 DB와 화면을 건드리지 않아요. Python 코드와 테스트만 써요.
> 4단계 후반에서 이 루프를 API로 열고, 실행 기록을 DB에 저장해요.

> **실습**: 빈칸 21개, 직접 써 보기 3곳, 맨 뒤에 원하면 해 보는 더 해 보기 3개예요.

> 이번 내용도 빈칸을 처음부터 끝까지 채워 보고, 단계마다 테스트와 ruff 결과가 아래 적힌 대로 나오는지 확인했어요.
> 안내 줄을 지운 경우와 깜빡 남긴 경우를 둘 다 해 봤어요. 터미널에서 돌려 보기는 PowerShell에서 해 봤어요.

---

## 제가 미리 해 둔 것

- PR #6 merge 뒤의 main에서 브랜치 `feat/agent-run-loop`을 만들었어요. 지금 이 브랜치에 있어요.
- `backend/app/runner/` 폴더를 만들고 빈 파일 `__init__.py`를 넣었어요. "이 폴더는 Python 패키지예요"라는 표시예요. 건드리지 않아요.
- 빈칸 템플릿을 넣었어요. `[4단계 1]`처럼 번호가 붙어 있어요.

```text
backend/
├── app/runner/
│   ├── __init__.py         # 패키지 표시 (빈 파일)
│   ├── messages.py         # 1번: LLM과 주고받는 말의 모양
│   ├── calculator.py       # 2-2번: 안전한 계산기 (직접 써 보기)
│   ├── tools.py            # 3-1번: 도구 목록과 도구 실행
│   ├── llm.py              # 4-1번: LLM 약속(인터페이스)과 가짜 LLM
│   └── loop.py             # 5-1번: 실행 루프
└── tests/
    ├── test_calculator.py  # 2-1번: 계산기 테스트 (직접 써 보기)
    ├── test_tools.py       # 3-2번
    ├── test_mock_llm.py    # 4-2번
    └── test_loop.py        # 5-2번 (직접 써 보기)
```

`uv` 명령은 모두 **backend 폴더**에서 쳐요 (`cd backend`). `git` 명령은 프로젝트 맨 위 폴더(`C:\agentlab`)에서 쳐요.

**지금 상태**

```text
uv run pytest        → 32 passed
uv run ruff check .  → All checks passed!
```

> 이번 테스트는 DB를 쓰지 않아요. 그래도 2단계에서 만든 `conftest.py`가 테스트를 시작할 때마다 테스트 DB를 준비해요 (`autouse=True`).
> 그래서 `docker compose up -d`로 PostgreSQL은 켜 둬요.

### 템플릿 푸는 법

1. 파일 맨 위 `# [4단계 ...]` 안내 줄을 먼저 지워요.
2. `Ctrl+A`로 전체를 고르고 `Ctrl+/`를 눌러요. 주석이 한 번에 풀려요.
3. `# # 설명`처럼 `#`이 두 개였던 줄은 풀고 나서도 `# 설명` 주석으로 남아요. 원래 설명 주석이에요.
4. `____`를 채우고 저장(`Ctrl+S`)해요. 저장하면 ruff가 줄 맞춤과 import 순서를 정리해요.

> 1번을 빼먹고 안내 줄까지 풀면, 그 줄이 코드가 돼서 `SyntaxError`가 나요. 그 줄을 지우면 돼요.

### "직접 써 보기"

- `____` 한 칸이 아니라 **몇 줄**을 직접 써요. 바로 위에 비슷한 코드가 있어서, 보고 따라 쓰면 돼요.
- 다 쓰면 `[직접 써 보기 ...]` 안내 주석 줄도 지워요.
- 막히면 정답 보기를 눌러요. 정답과 글자 하나까지 같지 않아도, 테스트가 통과하면 괜찮아요.

---

## 이번에 만들 것

```text
사용자: "계산: (2 + 3) * 4"
   │
   ▼
run_agent (실행 루프, 5번)
   │
   ├─ 스텝 1: LLM에게 대화 기록을 보여 주고 물어요 (4번 MockLLM)
   │          LLM: "calculator 도구를 불러 줘. expression은 (2 + 3) * 4"
   │          루프: 도구를 실행해요 (3번 run_tool → 2번 calculate) → "20"
   │          루프: 결과 "20"을 대화 기록에 넣어요
   │
   └─ 스텝 2: LLM에게 다시 물어요 (이번엔 기록 끝에 결과 "20"이 있어요)
              LLM: "결과: 20"  ← 도구를 부르지 않았으니 최종 답이에요. 끝!
```

**에이전트 = LLM + 도구 + 반복**이에요. LLM은 직접 계산하거나 DB를 볼 수 없어요.
대신 "이 도구를 이렇게 불러 줘"라고 말하면, 루프가 도구를 실행하고 결과를 다시 알려 줘요.
LLM이 더 부를 도구가 없다고 판단하면 최종 답을 해요.

### 왜 가짜 LLM(Mock)부터 만들어요?

- 진짜 LLM은 5단계에서 붙여요. 부를 때마다 시간과 돈이 들고, 같은 질문에도 대답이 조금씩 달라서 테스트하기 어려워요.
- 가짜 LLM은 정해 둔 규칙대로만 대답해요. Spring 테스트에서 Mockito로 가짜 빈을 넣는 것과 같은 생각이에요.
- 루프는 "LLM이라면 이런 메서드가 있다"는 **약속(인터페이스)**만 보고 만들어요. 그래서 5단계에서 진짜 LLM으로 바꿔 끼워도 루프 코드는 그대로예요.

이번에 만들 MockLLM의 규칙이에요.

| 대화 기록의 마지막 말 | MockLLM의 대답 |
|---|---|
| 도구 결과 (`role`이 `tool`) | 최종 답 `결과: {도구 결과}` |
| `계산:`으로 시작 (계산기를 쓸 수 있을 때) | 계산기 도구를 불러요 |
| 그 밖 | 최종 답 `(mock) {받은 말}` |

---

## 1. 말의 모양 정하기

**파일**: `backend/app/runner/messages.py`

LLM과 주고받는 말(`Message`)과, LLM이 도구를 부르는 요청(`ToolCall`)의 모양을 정해요.
1단계의 `AgentCreate`처럼 Pydantic `BaseModel`이에요. 위 예시의 대화 기록은 이렇게 생겼어요.

```text
[ Message(role="system",    content="You are a helpful assistant."),
  Message(role="user",      content="계산: (2 + 3) * 4"),
  Message(role="assistant", tool_call=ToolCall(name="calculator",
                                               arguments={"expression": "(2 + 3) * 4"})),
  Message(role="tool",      content="20"),
  Message(role="assistant", content="결과: 20") ]
```

주석을 풀고 `____` 2곳을 채워요.

#### 새로 나온 것

| 코드 | 뜻 |
|---|---|
| `Literal["system", "user", ...]` | 적어 둔 글자만 받아요. 다른 글자면 검사 에러가 나요 (Java의 enum과 비슷해요) |
| `dict[str, Any]` | 이름 → 값 사전이에요. `Any`는 어떤 타입이든 된다는 뜻이에요 (Java의 `Map<String, Object>`) |
| `content: str = ""` | 기본값이 빈 글자예요. 안 넘기면 `""`가 들어가요 |
| `ToolCall \| None = None` | 없어도 되는 값이고, 기본은 `None`이에요 (1단계 `description`과 같은 모양) |

<details>
<summary>정답 보기 (빈칸 2개)</summary>

```python
    role: Literal["system", "user", "assistant", "tool"]
```

```python
    tool_call: ToolCall | None = None
```

</details>

**확인**: 만든 모양으로 말 하나를 만들어 봐요.

```powershell
uv run python -c "from app.runner.messages import Message; print(Message(role='user', content='안녕'))"
```

```text
role='user' content='안녕' tool_call=None
```

`role`에 없는 글자를 넣으면 검사 에러가 나요. 마지막 몇 줄만 보면 돼요.

```powershell
uv run python -c "from app.runner.messages import Message; Message(role='robot')"
```

```text
role
  Input should be 'system', 'user', 'assistant' or 'tool' [type=literal_error, input_value='robot', input_type=str]
```

`uv run pytest` → `32 passed` (아직 새 테스트는 없어요)

**커밋 1**: `feat: LLM 메시지 모양`

---

## 2. 계산기 도구 만들기 (테스트 먼저)

### 왜 `eval`을 쓰면 안 돼요?

Python의 `eval`은 글자를 코드로 실행해요. 계산은 되지만, 글자에 코드가 섞여 있으면 그것까지 실행돼요.

```text
eval("2 + 3")                                    → 5
eval("__import__('os').remove('중요한 파일')")    → 파일이 지워져요!
```

LLM은 사용자의 말이나 웹 페이지의 글을 보고 도구에 넘길 값을 만들어요. 그 안에 누군가 일부러 넣은 명령이 섞여 있을 수 있어요.
그래서 **도구에 들어오는 값은 늘 믿지 않아요.** SQL 인젝션을 막으려고 `PreparedStatement`를 쓰는 것과 같은 생각이에요.

### 대신 식을 나무(AST)로 읽어요

`ast.parse`는 식을 실행하지 않고, 나무 모양으로 **읽기만** 해요.

```text
"2 + 3 * 4"를 읽으면

        BinOp (+)
        /       \
  Constant 2    BinOp (*)
                /       \
         Constant 3   Constant 4
```

`_evaluate`는 맨 위 마디부터 계산해요. 오른쪽 마디가 또 연산이라, 자기 자신을 다시 불러서 `3 * 4 = 12`를 먼저 구해요. 그다음 `2 + 12 = 14`예요.
숫자, `+ - * /`, 괄호, 앞에 붙은 빼기(`-3`)만 허락해요. 나머지(함수 호출, 변수, `**`)는 모두 `ValueError`로 거절해요.

### 2-1. 테스트 먼저 쓰기

**파일**: `backend/tests/test_calculator.py`

주석을 풀고 `____` 2곳을 채워요. 그리고 **직접 써 보기** 1곳이 있어요.

| 코드 | 뜻 |
|---|---|
| `with pytest.raises(ValueError):` | `with` 블록 안에서 이 예외가 나야 통과예요 (JUnit의 `assertThrows`) |

**직접 써 보기 2-1**: 바로 위 `test_rejects_code`를 보고, `"2 ** 10"`(거듭제곱)도 `ValueError`가 나는지 확인하는 테스트 `test_rejects_power`를 써요.
`**`를 막는 이유: `2 ** 100000000` 같은 식은 계산이 아주 오래 걸려서 서버가 멈출 수 있어요.

<details>
<summary>정답 보기 (빈칸 2개)</summary>

```python
    assert calculate("(2 + 3) * 4") == "20"
```

```python
    with pytest.raises(ValueError):
```

</details>

<details>
<summary>정답 보기 (직접 써 보기 2-1)</summary>

```python
def test_rejects_power() -> None:
    # **(거듭제곱)는 허락하지 않았어요. 2 ** 100000000처럼 아주 오래 걸리는 계산을 막아요.
    with pytest.raises(ValueError):
        calculate("2 ** 10")
```

주석 줄은 없어도 돼요.

</details>

**확인**: `uv run pytest` → 에러가 나야 정상이에요. 아직 `calculate`를 안 만들었거든요.

```text
E   ImportError: cannot import name 'calculate' from 'app.runner.calculator' (...)
...
1 error in 0.19s
```

> 테스트 파일을 불러오다 에러가 나면, pytest는 다른 테스트도 돌리지 않고 멈춰요. 그래서 `32 passed`도 안 보여요.

### 2-2. 계산기 만들기

**파일**: `backend/app/runner/calculator.py`

주석을 풀고 `____` 3곳을 채워요. 그리고 **직접 써 보기** 1곳이 있어요.

**직접 써 보기 2-2**: `OPERATORS`에 `ast.Add: operator.add,  # +` 줄이 있어요. 같은 모양으로 세 줄을 더 써요.

| 기호 | ast의 이름 | operator의 함수 |
|---|---|---|
| `+` | `ast.Add` | `operator.add` (이미 있어요) |
| `-` | `ast.Sub` | `operator.sub` |
| `*` | `ast.Mult` | `operator.mul` |
| `/` | `ast.Div` | `operator.truediv` |

**빈칸 힌트**: 연산 마디(`BinOp`)는 왼쪽 값을 `left`, 연산자를 `op`, 오른쪽 값을 `right`에 담고 있어요.
마지막 빈칸은 테스트가 기다리는 예외 이름이에요.

#### 새로 나온 것

| 코드 | 뜻 |
|---|---|
| `import ast`, `import operator` | Python에 들어 있는 모듈이에요. 따로 설치하지 않아요 |
| `{키: 값, ...}` | 사전(dict)이에요 (Java의 `Map`) |
| `isinstance(node, ast.BinOp)` | `node`가 `BinOp` 타입인지예요 (Java의 `instanceof`) |
| `type(node.op) in OPERATORS` | 연산자 종류가 사전의 키에 있는지예요 |
| `OPERATORS[type(node.op)](left, right)` | 사전에서 함수를 꺼내 바로 불러요. 예: `operator.add(2, 3)` → `5` |
| `raise ValueError(...)` | 예외를 던져요 (Java의 `throw new IllegalArgumentException(...)`) |
| `_evaluate` 안에서 `_evaluate`를 다시 부르기 | 재귀예요. Java와 같아요 |

<details>
<summary>정답 보기 (빈칸 3개)</summary>

```python
        left = _evaluate(node.left)
        right = _evaluate(node.right)
```

```python
    raise ValueError(f"unsupported expression: {ast.unparse(node)}")
```

</details>

<details>
<summary>정답 보기 (직접 써 보기 2-2)</summary>

```python
OPERATORS = {
    ast.Add: operator.add,  # +
    ast.Sub: operator.sub,  # -
    ast.Mult: operator.mul,  # *
    ast.Div: operator.truediv,  # /
}
```

</details>

**확인**: 빈칸만 채우고 직접 써 보기 전에 테스트하면 4개가 실패해요. 아직 `*`와 `/`를 모르거든요.

```text
E       ValueError: unsupported expression: 3 * 4
...
4 failed, 35 passed
```

세 줄을 다 쓰면 → `39 passed`

**커밋 2**: `feat: 안전한 계산기 도구`

---

## 3. 도구 목록과 도구 실행

### 3-1. 도구 목록

**파일**: `backend/app/runner/tools.py`

- `Tool`: 도구 하나예요. 이름 + 설명 + 실제로 일하는 Python 함수
- `TOOLS`: 지금 쓸 수 있는 도구 목록이에요. 지금은 계산기 하나예요
- `run_tool`: LLM이 부른 도구를 이름으로 찾아서 실행해요

`run_tool`은 도구가 실패해도 예외를 던지지 않고, `error: ...` 글자로 돌려줘요.
도구 하나가 실패했다고 루프가 멈추면 안 되거든요. 진짜 LLM은 이 에러를 보고 식을 고쳐서 다시 부르거나, 사용자에게 설명해요.

주석을 풀고 `____` 3곳을 채워요.

| 코드 | 뜻 |
|---|---|
| `Callable[..., str]` | 함수 타입이에요. 인자는 무엇이든 받고, 글자를 돌려줘요 |
| `function=calculate` | 괄호 없이 쓰면 함수를 **부르지 않고** 함수 자체를 넘겨요 (Java의 메서드 참조 `Calculator::calculate`) |
| `tool.function(**call.arguments)` | 사전을 "이름=값" 인자로 풀어서 넘겨요. `{"expression": "2 + 3"}` → `calculate(expression="2 + 3")` (1단계 `Agent(**data.model_dump())`와 같아요) |
| `try: ... except Exception as e:` | Java의 `try { } catch (Exception e) { }` |
| `f"error: {e}"` | 예외를 글자에 넣으면 예외 메시지가 들어가요. 예: `error: division by zero` |

<details>
<summary>정답 보기 (빈칸 3개)</summary>

```python
        function=calculate,
```

```python
                return tool.function(**call.arguments)
```

```python
                return f"error: {e}"
```

</details>

**확인**: `uv run pytest` → `39 passed`

### 3-2. 도구 테스트

**파일**: `backend/tests/test_tools.py`

주석을 풀고 `____` 1곳을 채워요. 없는 도구, 틀린 인자 이름도 에러 글자로 돌아오는지 보는 테스트가 들어 있어요.

<details>
<summary>정답 보기 (빈칸 1개)</summary>

```python
    assert run_tool(TOOLS, call) == "5"
```

</details>

**확인**: `uv run pytest` → `43 passed`

**커밋 3**: `feat: 도구 목록과 도구 실행`

---

## 4. LLM 약속과 가짜 LLM

### 4-1. LLMClient와 MockLLM

**파일**: `backend/app/runner/llm.py`

`LLMClient`는 "LLM이라면 `chat` 메서드가 있어야 해요"라는 약속이에요. 5번의 루프는 이 약속만 알아요.

```text
LLMClient (약속: chat(대화 기록, 도구 목록) → 다음 말 하나)
   ├── MockLLM        ← 이번에 만들어요
   └── (5단계) 진짜 LLM ← 같은 약속을 지키는 클래스를 하나 더 만들어요
```

Java로 쓰면 이런 모양이에요.

```java
interface LLMClient { Message chat(List<Message> messages, List<Tool> tools); }
class MockLLM implements LLMClient { ... }
```

주석을 풀고 `____` 4곳을 채워요.

| 빈칸 | 힌트 |
|---|---|
| `class MockLLM(____):` | 어떤 약속을 지키는 클래스인지예요 |
| `messages[____]` | 대화 기록의 **마지막** 말이에요 |
| `last.role == "____"` | 도구 결과의 `role`이에요 (1번에서 정한 네 가지 중 하나) |
| `tool_call=____` | 바로 위 줄에서 만든 변수예요 |

#### 새로 나온 것

| 코드 | 뜻 |
|---|---|
| `class LLMClient(ABC):` | 추상 클래스예요. `LLMClient()`처럼 바로 객체를 만들 수 없어요 |
| `@abstractmethod` | 자식 클래스가 꼭 만들어야 하는 메서드예요. 안 만들면 객체를 만들 때 `TypeError`가 나요 |
| `def chat(...) -> Message: ...` | 몸통 자리의 `...`는 "선언만 있어요"라는 표시예요 (Java 인터페이스 메서드의 `;`) |
| `self` | 객체 자신이에요 (Java의 `this`). 메서드의 첫 번째 인자로 꼭 써요 |
| `class MockLLM(LLMClient):` | 괄호 안이 부모 클래스예요 (Java의 `implements LLMClient`) |
| `messages[-1]` | 번호를 음수로 쓰면 뒤에서부터 세요. `-1`은 마지막이에요 (3단계 JS의 `.at(-1)`과 같아요) |
| `[tool.name for tool in tools]` | 도구 목록에서 이름만 모은 목록이에요 (1단계 `api/agents.py`의 `[AgentRead.model_validate(agent) for agent in agents]`와 같은 모양) |
| `startswith`, `removeprefix`, `strip` | 글자 함수예요. 이 글자로 시작하는지 / 앞부분 떼기 / 앞뒤 공백 지우기 |

<details>
<summary>정답 보기 (빈칸 4개)</summary>

```python
class MockLLM(LLMClient):
```

```python
        last = messages[-1]
```

```python
        if last.role == "tool":
```

```python
            return Message(role="assistant", tool_call=call)
```

</details>

**확인**: `uv run pytest` → `43 passed`

### 4-2. MockLLM 테스트

**파일**: `backend/tests/test_mock_llm.py`

주석을 풀고 `____` 1곳을 채워요. 위 규칙 표의 세 가지와, 계산기를 쓸 수 없을 때를 확인해요.

<details>
<summary>정답 보기 (빈칸 1개)</summary>

```python
    assert reply.tool_call.name == "calculator"
```

</details>

**확인**: `uv run pytest` → `47 passed`

**커밋 4**: `feat: LLM 인터페이스와 Mock LLM`

---

## 5. 실행 루프

### 5-1. run_agent

**파일**: `backend/app/runner/loop.py`

이번 단계의 핵심이에요. `"계산: (2 + 3) * 4"`를 넣으면 이렇게 돌아요.

| 바퀴 | LLM이 보는 기록의 마지막 말 | LLM의 대답 | 루프가 하는 일 |
|---|---|---|---|
| 1 | user: `계산: (2 + 3) * 4` | 계산기 호출 | 도구 실행 → 기록에 tool: `20` 추가 |
| 2 | tool: `20` | `결과: 20` | 도구 호출이 없으니 `completed`로 끝 |

2단계에서 넣은 `max_steps`(최대 스텝)가 여기서 쓰여요.
LLM이 최종 답 없이 도구만 계속 부르면 루프가 끝나지 않아요. 그래서 정해 둔 횟수를 다 쓰면 `max_steps_exceeded`로 멈춰요.

주석을 풀고 `____` 4곳을 채워요.

| 빈칸 | 힌트 |
|---|---|
| `range(1, max_steps + ____)` | `max_steps`번 돌아야 해요. `range`는 끝 숫자를 빼요 |
| `messages.____(reply)` | 목록 끝에 넣는 함수예요 (Java의 `add`) |
| `reply.tool_call is ____` | 도구를 **안** 불렀으면 최종 답이에요 |
| `status="____"` | 스텝을 다 써도 답이 없을 때의 상태예요 (`RunResult`의 주석을 봐요) |

#### 새로 나온 것

| 코드 | 뜻 |
|---|---|
| `for number in range(1, n):` | `number`가 1부터 n-1까지 돌아요. 끝 숫자 n은 안 들어가요 |
| `messages.append(reply)` | 목록 끝에 넣어요 (Java의 `list.add`) |
| `x is None` | `None`인지 확인해요 (Java의 `== null`). Python은 `None`을 `is`로 비교해요 |
| 반복문 안의 `return` | 최종 답이 나오면 바로 함수를 끝내요 (Java와 같아요) |
| `if __name__ == "__main__":` | 이 파일을 직접 실행할 때만 도는 부분이에요 (Java의 `main` 메서드) |
| `sys.argv[1]` | 터미널에서 넘긴 첫 번째 값이에요. `[0]`은 파일 이름이에요 (Java `main(String[] args)`의 `args[0]`) |
| `model_dump_json(indent=2)` | Pydantic 객체를 줄을 나눈 JSON 글자로 바꿔요 |

<details>
<summary>정답 보기 (빈칸 4개)</summary>

```python
    for number in range(1, max_steps + 1):
```

```python
        messages.append(reply)
```

```python
        if reply.tool_call is None:
```

```python
    return RunResult(status="max_steps_exceeded", output=None, steps=steps)
```

</details>

**확인**: `uv run pytest` → `47 passed`

### 5-2. 루프 테스트

**파일**: `backend/tests/test_loop.py`

주석을 풀고 `____` 1곳을 채워요. 그리고 **직접 써 보기** 1곳이 있어요.

**빈칸 힌트**: MockLLM은 도구 결과를 받으면 `결과: {도구 결과}`라고 대답해요. `(2 + 3) * 4`는 얼마일까요?

**직접 써 보기 5-2**: 위 테스트들을 보고, `"계산: 1 / 0"`을 넣으면 `status`가 `completed`이고 최종 답이 `결과: error: division by zero`인지 확인하는 테스트 `test_tool_error_is_reported`를 써요.
도구가 실패해도 루프는 멈추지 않고, 에러를 본 LLM이 최종 답을 한다는 걸 확인하는 테스트예요.

<details>
<summary>정답 보기 (빈칸 1개)</summary>

```python
    assert result.output == "결과: 20"
```

</details>

<details>
<summary>정답 보기 (직접 써 보기 5-2)</summary>

```python
def test_tool_error_is_reported() -> None:
    result = run_agent(MockLLM(), PROMPT, "계산: 1 / 0", max_steps=5, tools=TOOLS)

    assert result.status == "completed"
    assert result.output == "결과: error: division by zero"
```

</details>

**확인**: `uv run pytest` → `51 passed`

**커밋 5**: `feat: 에이전트 실행 루프`

---

## 6. 직접 돌려 보기

backend 폴더에서 쳐요. 따옴표 안이 사용자가 보내는 말이에요.

```powershell
uv run python -m app.runner.loop "계산: (2 + 3) * 4"
```

```text
{
  "status": "completed",
  "output": "결과: 20",
  "steps": [
    {
      "number": 1,
      "reply": {
        "role": "assistant",
        "content": "",
        "tool_call": {
          "name": "calculator",
          "arguments": {
            "expression": "(2 + 3) * 4"
          }
        }
      },
      "tool_result": "20"
    },
    {
      "number": 2,
      "reply": {
        "role": "assistant",
        "content": "결과: 20",
        "tool_call": null
      },
      "tool_result": null
    }
  ]
}
```

다른 말도 넣어 봐요. `"output"` 줄만 적었어요.

| 넣은 말 | `"output"` |
|---|---|
| `"안녕"` | `(mock) 안녕` (스텝 1개로 끝나요) |
| `"계산: 1 / 0"` | `결과: error: division by zero` |
| `"계산: __import__('os').getcwd()"` | `결과: error: unsupported expression: __import__('os').getcwd()` |

마지막 줄을 보세요. 코드가 실행되지 않고 거절됐어요. 2번에서 `eval` 대신 AST로 만든 덕분이에요.

> `-m app.runner.loop`: `app/runner/loop.py`를 **모듈**로 실행해요.
> `python app/runner/loop.py`처럼 파일 경로로 실행하면 `ModuleNotFoundError: No module named 'app'`가 나요.
> 파일이 있는 폴더(`app/runner`)를 기준으로 `app`을 찾기 때문이에요.

---

## 7. 더 해 보기 (선택)

여유가 있으면 해 보세요. 안 해도 PR에는 문제없어요. 했다면 커밋을 하나 더 해요.
(예: `feat: 식 길이 제한, 글자 수 도구, 끝나지 않는 LLM 테스트`)

### 7-1. 너무 긴 식 거절하기

아주 긴 식은 읽기만 해도 시간이 걸려요. `calculate` 맨 앞에서, 식이 100글자보다 길면 `ValueError`를 던져 보세요.
테스트도 하나 써요. **힌트**: 글자 수는 `len(expression)`, 긴 식은 `"1 + " * 100 + "1"`처럼 만들 수 있어요.

<details>
<summary>정답 보기</summary>

`calculator.py`의 `calculate` 맨 앞:

```python
def calculate(expression: str) -> str:
    # 너무 긴 식은 읽기 전에 거절해요.
    if len(expression) > 100:
        raise ValueError("expression is too long")
```

`test_calculator.py` 맨 아래:

```python
def test_rejects_long_expression() -> None:
    # "1 + 1 + ... + 1"처럼 아주 긴 식이에요.
    with pytest.raises(ValueError):
        calculate("1 + " * 100 + "1")
```

`uv run pytest` → `52 passed`

</details>

### 7-2. 두 번째 도구: 글자 수 세기

`"글자수: hello"`라고 말하면 글자 수를 세는 도구 `count_chars`를 불러서 `결과: 5`라고 대답하게 해 보세요. 세 곳을 고쳐요.

1. `tools.py`: 함수 `count_chars(text: str) -> str`를 만들고 `TOOLS`에 넣어요 (계산기와 같은 모양)
2. `llm.py`: 규칙 ②를 보고, `"글자수:"`로 시작하면 `count_chars`를 부르는 규칙을 하나 더 넣어요
3. `test_loop.py`: `"글자수: hello"` → `결과: 5`인지 확인하는 테스트

<details>
<summary>정답 보기</summary>

`tools.py`: `TOOLS` 위에 함수를, `TOOLS` 안에 도구를 넣어요.

```python
# 글자 수를 세요. 예: "hello" → "5"
def count_chars(text: str) -> str:
    return str(len(text))
```

```python
    Tool(
        name="count_chars",
        description="글자 수를 세요. 예: hello → 5",
        function=count_chars,
    ),
```

`llm.py`: 규칙 ③ 바로 위에 넣어요.

```python
        # 규칙 ④: "글자수:"로 시작하면 글자 수 세기 도구를 불러요.
        if last.content.startswith("글자수:") and "count_chars" in tool_names:
            text = last.content.removeprefix("글자수:").strip()
            call = ToolCall(name="count_chars", arguments={"text": text})
            return Message(role="assistant", tool_call=call)
```

`test_loop.py` 맨 아래:

```python
def test_count_chars() -> None:
    result = run_agent(MockLLM(), PROMPT, "글자수: hello", max_steps=5, tools=TOOLS)

    assert result.output == "결과: 5"
```

`uv run pytest` → `53 passed`. 돌려 보기: `uv run python -m app.runner.loop "글자수: 안녕하세요"` → `"output": "결과: 5"`

</details>

### 7-3. 끝나지 않는 가짜 LLM 만들기

`LLMClient`를 직접 구현해서, **최종 답 없이 계산기만 계속 부르는** 가짜 LLM을 `test_loop.py`에 만들어 보세요.
그리고 `max_steps=3`으로 돌리면 스텝 3개를 쓰고 `max_steps_exceeded`로 멈추는지 확인해요.
5단계에서 진짜 LLM을 끼우는 것과 같은 연습이에요. 약속만 지키면 루프는 어떤 LLM이든 받아요.

<details>
<summary>정답 보기</summary>

`test_loop.py`의 import를 이렇게 바꾸고:

```python
from app.runner.llm import LLMClient, MockLLM
from app.runner.loop import run_agent
from app.runner.messages import Message, ToolCall
from app.runner.tools import TOOLS, Tool
```

맨 아래에 넣어요.

```python
# 늘 계산기만 부르는 가짜 LLM이에요. 최종 답을 하지 않아요.
class AlwaysCalculateLLM(LLMClient):
    def chat(self, messages: list[Message], tools: list[Tool]) -> Message:
        call = ToolCall(name="calculator", arguments={"expression": "1 + 1"})
        return Message(role="assistant", tool_call=call)


def test_stops_llm_that_never_answers() -> None:
    result = run_agent(AlwaysCalculateLLM(), PROMPT, "안녕", max_steps=3, tools=TOOLS)

    assert result.status == "max_steps_exceeded"
    assert len(result.steps) == 3
```

`uv run pytest` → `54 passed` (7-1, 7-2까지 했을 때)

</details>

---

## 8. README 업데이트

**README.md**

1. 5번째 줄: `현재 상태: **4단계 진행 중** (실행 루프 완료, 실행 API 예정)`
2. "### 프론트엔드" 부분이 끝나고 "### 테스트" 바로 위에 이 내용을 넣어요.

   ````markdown
   ### 실행 루프 돌려 보기

   DB 없이, 가짜 LLM(Mock)으로 에이전트 실행 루프를 터미널에서 돌려 봐요.

   ```bash
   cd backend
   uv run python -m app.runner.loop "계산: (2 + 3) * 4"
   ```
   ````

**커밋 6**: `docs: README에 실행 루프 돌려 보기 추가`

### 8-1. 커밋할 파일 정리

명령은 프로젝트 맨 위 폴더(`C:\agentlab`)에서 쳐요. 이번에도 `git add .`는 쓰지 말고 파일을 골라서 넣어요.

| 커밋 | 언제 | 파일 |
|---|---|---|
| 1 `feat: LLM 메시지 모양` | 1번 뒤 | `backend/app/runner/__init__.py`, `backend/app/runner/messages.py`, `docs/guide/04-agent-run-loop.md` |
| 2 `feat: 안전한 계산기 도구` | 2번 뒤 | `backend/app/runner/calculator.py`, `backend/tests/test_calculator.py` |
| 3 `feat: 도구 목록과 도구 실행` | 3번 뒤 | `backend/app/runner/tools.py`, `backend/tests/test_tools.py` |
| 4 `feat: LLM 인터페이스와 Mock LLM` | 4번 뒤 | `backend/app/runner/llm.py`, `backend/tests/test_mock_llm.py` |
| 5 `feat: 에이전트 실행 루프` | 5번 뒤 | `backend/app/runner/loop.py`, `backend/tests/test_loop.py` |
| (선택) 더 해 보기 | 7번 뒤 | 7번에서 바꾼 파일 |
| 6 `docs: README에 실행 루프 돌려 보기 추가` | 8번 뒤 | `README.md` |

> 아직 채우지 않은 템플릿 파일은 커밋하지 않아요. 단계마다 그 단계에서 채운 파일만 넣어요.

---

## 9. PR 만들고 merge하기

1. `git push -u origin feat/agent-run-loop`
2. GitHub에서 PR을 만들어요. 제목은 `feat: 에이전트 실행 루프 (4단계 전반)`이에요. (**제목 칸을 꼭 확인**해요)
3. 이번엔 화면이 없어요. "화면" 대신 **"실행 예시"** 섹션을 만들고, 6번의 돌려 보기 결과(JSON)를 붙여요.
4. **merge하기 전에 저에게 리뷰를 요청하세요.**
5. 리뷰 반영 → **Create a merge commit** → 로컬 정리 (`git switch main`, `git pull`, `git branch -d feat/agent-run-loop`)

---

## 10. 자주 만나는 에러

| 증상 | 원인 | 해결 |
|---|---|---|
| 파일 첫 줄에서 `SyntaxError: invalid syntax. Perhaps you forgot a comma?` | `# [4단계 ...]` 안내 줄까지 주석을 풀었어요 | 그 줄을 지워요 |
| `ruff check`에서 ``F821 Undefined name `____` `` | 빈칸이 남아 있어요 | `Ctrl+Shift+F`로 `____`를 찾아요 |
| `Input should be 'system', 'user', 'assistant' or '____'` | 1번 `Literal`의 `"____"`를 안 채웠어요. 따옴표 안이라 ruff가 못 잡아요 | `"tool"` |
| `ImportError: cannot import name 'calculate'` | 2-1 바로 뒤에는 정상이에요 | 2-2를 해요 |
| `ValueError: unsupported expression: 3 * 4` | 직접 써 보기 2-2의 세 줄이 빠졌어요 | `OPERATORS`에 `-`, `*`, `/`를 넣어요 |
| `TypeError: Can't instantiate abstract class MockLLM without an implementation for abstract method 'chat'` | `MockLLM`의 메서드 이름이 `chat`이 아니에요 (오타) | `def chat(` |
| 돌려 볼 때 `IndexError: list index out of range` | 따옴표 안의 말을 안 넘겼어요 | `uv run python -m app.runner.loop "안녕"` |
| 돌려 볼 때 `No module named 'app'` | backend 폴더가 아닌 곳에서 실행했거나, 파일 경로로 실행했어요 | `cd backend` 후 `-m app.runner.loop` |
| 테스트 시작부터 DB 연결 에러 (`OperationalError`) | PostgreSQL이 꺼져 있어요. 이번 테스트도 conftest가 테스트 DB를 준비해요 | `docker compose up -d` |

## 11. 완료 체크리스트

- [ ] `uv run pytest` → `51 passed` (더 해 보기를 모두 했으면 54)
- [ ] `uv run ruff check .` → `All checks passed!`
- [ ] `uv run python -m app.runner.loop "계산: (2 + 3) * 4"` → `"output": "결과: 20"`
- [ ] `[4단계`, `[직접 써 보기` 안내 줄과 `____`가 남아 있지 않아요 (`Ctrl+Shift+F`로 검색)
- [ ] 커밋 6개 (더 해 보기를 했으면 7개)
- [ ] PR → 리뷰 → merge

## 다음: 4단계 후반 (미리 보기)

- `runs` 테이블: 실행 한 번의 입력, 결과, 스텝을 저장해요
- `POST /api/agents/{id}/runs`: 저장된 에이전트의 시스템 프롬프트와 `max_steps`로 이 루프를 돌려요
- `conftest.py`의 `TRUNCATE`에 새 테이블을 넣어요 (2단계에서 미뤄 둔 일)
