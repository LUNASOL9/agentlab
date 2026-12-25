import pytest

from app.runner.calculator import calculate


def test_multiplication_before_addition() -> None:
    # 곱하기를 먼저 해요. 2 + 12 = 14
    assert calculate("2 + 3 * 4") == "14"


def test_parentheses_first() -> None:
    # 괄호 안을 먼저 해요. 5 * 4 = 20
    assert calculate("(2 + 3) * 4") == "20"


def test_division_gives_decimal() -> None:
    assert calculate("7 / 2") == "3.5"


def test_negative_number() -> None:
    assert calculate("-3 + 5") == "2"


# pytest.raises(예외): with 블록 안에서 이 예외가 나야 통과예요. (JUnit의 assertThrows)
def test_rejects_code() -> None:
    with pytest.raises(ValueError):
        calculate("__import__('os').getcwd()")


# [직접 써 보기 2-1] 위 테스트를 보고, "2 ** 10"도 ValueError가 나는지 확인하는 테스트를 써요.
def test_rejects_power() -> None:
    with pytest.raises(ValueError):
        calculate("2 ** 10")


def test_division_by_zero() -> None:
    with pytest.raises(ZeroDivisionError):
        calculate("1 / 0")
