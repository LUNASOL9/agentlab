import ast
import operator

# 계산기가 허락하는 연산자예요. 여기 없는 것(함수 호출, 변수, ** 등)은 모두 거절해요.
# 키는 ast의 연산자 종류, 값은 그 계산을 하는 함수예요. (operator.add(2, 3) → 5)
OPERATORS = {
    ast.Add: operator.add,  # +
    ast.Sub: operator.sub,  # -
    ast.Mult: operator.mul,  # *
    ast.Div: operator.truediv,  # /
    # [직접 써 보기 2-2] 위 줄처럼 -, *, / 세 줄을 써요. (가이드의 표 참고)
}


# 글자로 된 식을 계산해서, 결과를 글자로 돌려줘요. 예: "2 + 3 * 4" → "14"
# eval("2 + 3")처럼 Python에게 그대로 실행시키면 안 돼요. LLM이 보낸 글자에
# "__import__('os').remove('파일')" 같은 코드가 섞여 있으면 그것까지 실행되거든요.
# 그래서 식을 나무 모양(AST)으로 읽은 다음, 허락한 것만 직접 계산해요.
def calculate(expression: str) -> str:

    if len(expression) > 100:
        raise ValueError("expression is too long")

    # mode="eval": 식 하나로 읽어요. 식이 아니면(예: "2 +") SyntaxError가 나요.
    tree = ast.parse(expression, mode="eval")
    # tree.body: 나무의 맨 위 마디예요. 여기서부터 계산해요.
    value = _evaluate(tree.body)
    return str(value)


# 마디(node) 하나를 계산해요. 마디 안에 또 마디가 있으면 자기 자신을 다시 불러요. (재귀)
def _evaluate(node: ast.expr) -> int | float:
    # 숫자 마디예요. 숫자를 그대로 돌려줘요.
    # type(...) in (int, float): 정수나 소수만 받아요. (True, False, 글자는 안 돼요)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    # 두 값 사이의 연산 마디예요. 예: 2 + 3
    # 왼쪽과 오른쪽을 먼저 계산하고, 연산자에 맞는 함수로 합쳐요.
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left = _evaluate(node.left)
        right = _evaluate(node.right)
        return OPERATORS[type(node.op)](left, right)
    # 앞에 빼기가 붙은 마디예요. 예: -3
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_evaluate(node.operand)
    # 그 밖의 마디는 모두 거절해요. ast.unparse: 마디를 다시 글자로 바꿔요.
    raise ValueError(f"unsupported expression: {ast.unparse(node)}")
