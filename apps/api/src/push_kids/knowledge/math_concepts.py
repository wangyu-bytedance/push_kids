"""The bounded, shared identity for elementary two-part number decomposition."""

import re
import unicodedata

from push_kids.knowledge.normalization import normalize_knowledge_name

DECOMPOSITION_NAME = "数的分与合"
DECOMPOSITION_CATEGORY = "数的分与合"
DECOMPOSITION_EXCLUDED_CATEGORIES = (
    "质因数",
    "数位",
    "进位",
    "退位",
    "凑十",
    "加减法",
    "加法",
    "减法",
    "乘法",
    "除法",
)
DECOMPOSITION_RULES = """小学数学1至10的小整数拆成两部分并合回原数，统一知识主题为“数的分与合”。
category也是“数的分与合”。
“6的分解”“7的分解与组成”“6以内数的分与合”在同一教学概念下保存各自的实际已学数字或范围。
具体数字和范围逐项保留在对应来源的evidence.detail，只有“6的分解”不能推断已经学过6以内全部数。
同批不同数的分合合成一项，后续的新数或范围追加到同一概念身份，历史内容不能补成本次学过的范围。
算式仅表达同一个分合关系时一并保留；独立考查的加减运算、凑十、进退位、数位组成及质因数分解分别检查。
普通数字变化不使这个主题拆成多个复习，其他数学目标仍按其具体规则、方法、条件及对象范围判断。"""
DECOMPOSITION_NUMBERS = tuple(str(n) for n in range(1, 11)) + tuple("一二三四五六七八九十")
_SKILLS = ("分与合", "分合", "分解与组成", "分解和组成", "分解组成", "分解")
_ALIASES = frozenset(
    f"{number}{scope}{noun}{possessive}{skill}"
    for number in DECOMPOSITION_NUMBERS
    for scope in ("", "以内")
    for noun in ("", "数")
    for possessive in ("", "的")
    for skill in _SKILLS
)
_KNOWN_NAMES = _ALIASES | {DECOMPOSITION_NAME}
DECOMPOSITION_ALIASES = tuple(sorted(_KNOWN_NAMES))
# Explicit alternatives also work in MySQL 5.7's byte-oriented POSIX regex engine.
_FULLWIDTH_NUMBERS = tuple(
    "".join(chr(ord(digit) + 0xFEE0) for digit in str(number)) for number in range(1, 11)
)
_NUMBER_PATTERN = "(" + "|".join((*DECOMPOSITION_NUMBERS, *_FULLWIDTH_NUMBERS)) + ")"
DECOMPOSITION_PARALLEL_PATTERN = (
    rf"^{_NUMBER_PATTERN}((和|与|及|、|,|，){_NUMBER_PATTERN}){{1,9}}"
    rf"(的)?(数(的)?)?({'|'.join(_SKILLS)})$"
)
_PARALLEL_DECOMPOSITION = re.compile(DECOMPOSITION_PARALLEL_PATTERN)
_SINGLE_NUMBER_PATTERN = rf"{_NUMBER_PATTERN}(以内)?(数)?(的)?({'|'.join(_SKILLS)})"
_CONTROLLED_NUMBER_PATTERN = f"({_SINGLE_NUMBER_PATTERN}|{DECOMPOSITION_PARALLEL_PATTERN[1:-1]})"
# A qualifier must connect the full canonical concept to a controlled numeric instance.
# Keep the same bounded POSIX-compatible grammar for Python, SQLite and MySQL 5.7.
DECOMPOSITION_QUALIFIED_PATTERN = (
    rf"^({DECOMPOSITION_NAME}(:|：){_CONTROLLED_NUMBER_PATTERN}"
    rf"|{_CONTROLLED_NUMBER_PATTERN}(:|：){DECOMPOSITION_NAME})$"
)
_QUALIFIED_DECOMPOSITION = re.compile(DECOMPOSITION_QUALIFIED_PATTERN)


def is_number_decomposition(subject: str | None, name: str, category: str = "") -> bool:
    if subject is None or subject.strip() != "数学":
        return False
    if any(marker in category for marker in DECOMPOSITION_EXCLUDED_CATEGORIES):
        return False
    compact = re.sub(r"\s+", "", unicodedata.normalize("NFKC", name))
    return normalize_knowledge_name(name) in _KNOWN_NAMES or bool(
        _PARALLEL_DECOMPOSITION.fullmatch(compact) or _QUALIFIED_DECOMPOSITION.fullmatch(compact)
    )


def knowledge_identity(subject: str | None, name: str, category: str) -> tuple[str, str]:
    if is_number_decomposition(subject, name, category):
        return DECOMPOSITION_NAME, DECOMPOSITION_CATEGORY
    return name, category
