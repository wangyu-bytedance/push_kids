"""Bounded mathematical identities supported by concrete elementary exercises."""

from __future__ import annotations

import re
import unicodedata

from push_kids.knowledge.catalog_contracts import CanonicalDefinition, PointDefinition

MATH_STANDARD_POINT = "MA-S1-NA-01.1"
_REVISION = "IDENTIFY-ID-FIRST-02"
_METHODS = {
    "directional-ordinal": (
        "按方向确定数列中的序数位置",
        "visible-integer-sequence",
        "locate-by-direction",
        "按指定方向在给出的数列中确定一个数的位置或指定位置上的数",
    ),
    "integer-comparison": (
        "20以内整数符号比较",
        "integer-0-20",
        "compare-symbols",
        "用比较符号表示两个20以内非负整数的大小关系",
    ),
    "decimal-place": (
        "两位数十位和个位辨认",
        "integer-10-99",
        "identify-place",
        "辨认材料中两位数的十位数字和个位数字",
    ),
}
_UNSUPPORTED = re.compile(
    r"无法|不清|模糊|遮挡|未知|待补|不确定|疑似|[?？]|"
    r"加|减|乘|除|求和|求差|之和|之差|进位|退位|运算|计算|分数|小数|负数|百分数|"
    r"从小到大|从大到小|按大小排列|找规律|交换|调换|组成最|组数|单位换算|"
    r"[+＋×÷/]|\d\s*[-−]|[-−]\s*\d|\d\.\d"
)
_SYMBOL_PAIR = re.compile(
    r"(?<![\d.])([0-9]{1,2})\s*(?:[○〇◯><=□]|\(\s*\))\s*([0-9]{1,2})(?![\d.])"
)
_WORD_PAIR = re.compile(
    r"(?:在)?([0-9]{1,2})\s*(?:和|与)\s*([0-9]{1,2})之间.{0,20}(?:大于|小于|等于|比较)"
)
_QUESTION_LABEL = re.compile(
    r"^[0-9一二三四五六七八九十第题页行列上下左右中部角小大区、.()\- ]{1,40}: *",
    re.MULTILINE,
)


def _valid_evidence(method: str, evidence: str) -> bool:
    if not evidence.strip() or len(evidence) > 6400 or _UNSUPPORTED.search(evidence):
        return False
    if method == "directional-ordinal":
        return bool(
            re.search(r"(?:从|由|自)\s*[左右]|[左右](?:边|面|侧)?(?:往|向|起|开始|数)", evidence)
            and re.search(r"第\s*(?:[1-9][0-9]?|[一二三四五六七八九十几]|[(_□])", evidence)
            and re.search(r"(?<!\d)\d{1,2}(?:[\s,、;]+\d{1,2}){2,}(?!\d)", evidence)
            and not re.search(r"比较|十位|个位|大小|排名|名次|间隔", evidence)
        )
    if re.search(r"[0-9]{3,}", evidence):
        return False
    numbers = [int(n) for n in re.findall(r"[0-9]+", evidence)]
    if method == "integer-comparison":
        return (
            bool(numbers)
            and max(numbers) <= 20
            and not re.search(r"排列|排序|第几|十位|个位|厘米|千克|小时|分钟", evidence)
            and bool(_SYMBOL_PAIR.search(evidence) or _WORD_PAIR.search(evidence))
        )
    return (
        bool(numbers)
        and max(numbers) <= 99
        and not _SYMBOL_PAIR.search(evidence)
        and not _WORD_PAIR.search(evidence)
        and "十位" in evidence
        and "个位" in evidence
        and bool(re.search(r"(?<!\d)[1-9][0-9](?:的|里面|中)", evidence))
    )


def resolve_math_method(
    method: str, evidence: str
) -> tuple[CanonicalDefinition, PointDefinition] | None:
    """Recheck a registered method against direct evidence during confirmation."""
    # The page and confirmation share the same bounded locator：stem evidence.
    # A question number never supplies a range, arithmetic sign or ordinal.
    text = _QUESTION_LABEL.sub("", unicodedata.normalize("NFKC", evidence))
    if method not in _METHODS or not _valid_evidence(method, text):
        return None
    name, domain, point_code, rule = _METHODS[method]
    return (
        CanonicalDefinition(
            scope_key="public",
            subject_name="数学",
            kind="math",
            code=method,
            name=name,
            structured_identity={"method_code": method, "number_domain": domain},
            source_kind="controlled_rule",
            source_reference="IDENTIFY-ID-FIRST-02 §3–7 · " + MATH_STANDARD_POINT,
            revision=_REVISION,
        ),
        PointDefinition(code=point_code, name=name, rule=rule),
    )


def math_objective(text: str) -> str:
    """Remove an introductory strategy only when the task explicitly asks to compare."""
    return re.sub(r"(?:根据|依据|借助|利用)(?:20以内)?数的顺序(?=比较)", "", text)


def resolve_standard_math(
    *, point_code: str, subject: str, name: str, focus: str, evidence: str
) -> CanonicalDefinition | None:
    """Resolve only supported goals under an already verified public standards point."""
    if point_code != MATH_STANDARD_POINT or subject != "数学":
        return None
    goal = math_objective(unicodedata.normalize("NFKC", name + " " + focus))
    if len(name) > 120 or len(focus) > 200 or _UNSUPPORTED.search(goal):
        return None
    comparison = bool(re.search(r"比较|大小", goal))
    place = bool(re.search(r"数位(?!置)|位值|十位|个位", goal))
    ordinal = bool(re.search(r"序数|第几|几和第几", goal))
    if sum((comparison, place, ordinal)) != 1 or re.search(r"排序|百位|千位", goal):
        return None
    if not ordinal and re.search(r"排列|顺序", goal):
        return None
    method = (
        "directional-ordinal"
        if ordinal
        else "integer-comparison"
        if comparison
        else "decimal-place"
    )
    result = resolve_math_method(method, evidence)
    return result[0] if result else None
