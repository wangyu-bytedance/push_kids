"""Closed standards keywords and objective-specific evidence rules; no network I/O."""

from __future__ import annotations

import re

# Public search vocabulary, never interpolated with a model or family's text.
# These terms request evidence; they do not assert a topic belongs to a grade.
STANDARD_KEYWORDS = {
    "math-fraction": "分数",
    "pinyin-tone": "汉语拼音 声调",
    "english-alphabet": "字母",
    "english-present-simple": "一般现在时",
    "math-number-sequence": "数的顺序",
    "math-number-ordinal": "事物的顺序",
    "math-number-comparison": "数的大小",
    "math-number-place": "数位",
    "math-add-subtract": "加减法",
    "math-add-subtract-application": "加减法解决问题",
    "math-triangle-counting": "数三角形",
    "math-multiplication": "乘法",
    "math-division": "除法",
    "pinyin-nasal": "鼻韵母",
    "chinese-radicals": "偏旁部首",
    "english-phonics": "自然拼读",
    "english-noun-plural": "名词复数",
}


def _qualifiers_match(target: str, text: str, pairs: tuple[tuple[str, str], ...]) -> bool:
    for positive, negative in pairs:
        if negative in target:
            if negative not in text:
                return False
        elif positive in target and positive not in text.replace(negative, ""):
            return False
    return True


def _specific_terms_match(target: str, text: str, generic: tuple[str, ...]) -> bool:
    """Do not certify a named radical, phoneme or spelling from a broad topic mention."""
    remainder = target.casefold()
    actions = (
        "认识",
        "理解",
        "辨认",
        "辨读",
        "识别",
        "辨别",
        "学习",
        "掌握",
        "了解",
        "运用",
        "常见",
        "常用",
        "能够",
        "正确",
        "的",
        "及",
        "和",
        "与",
    )
    for term in sorted((*generic, *actions), key=len, reverse=True):
        remainder = remainder.replace(term, " ")
    for term in re.findall(r"[a-z]+|[\u3400-\u9fff]+", remainder):
        if re.fullmatch(r"[a-z]+", term):
            if not re.search(r"\b" + re.escape(term) + r"\b", text):
                return False
        elif term not in text:
            return False
    return True


def supports_extended_standard(concept: str, text: str, target: str) -> bool:
    """Require the specific skill; a shared broad standard is never a knowledge identity."""
    target = target.casefold()
    if concept.startswith("math-"):
        if any(term in target and term not in text for term in ("分数", "小数", "百分数")):
            return False
        ranges = re.findall(
            r"(?:[0-9零一二三四五六七八九十百千万两]+以内|[一二三四五六两]位数)", target
        )
        if any(term not in text for term in ranges):
            return False
    if concept == "math-number-sequence":
        return bool(re.search(r"数序|数的顺序|顺序.{0,6}排列.{0,3}(?:整数|自然数)", text))
    if concept == "math-number-ordinal":
        if any(term in target and term not in text for term in ("左", "右", "方向")):
            return False
        return bool(re.search(r"序数|第几|用数表示.{0,12}事物的顺序", text))
    if concept == "math-number-comparison":
        # Fractions/decimals are separately scoped; bare 图形大小 is not number comparison.
        return bool(re.search(r"(?:整数|自然数|数)的?大小|比较(?:整数|自然数)", text)) and not bool(
            re.search(r"分数|小数|百分数", text)
        )
    if concept == "math-number-place":
        return bool(re.search(r"数位|位值|计数单位|个位.{0,3}十位", text))
    if concept in {"math-add-subtract", "math-add-subtract-application"}:
        if not re.search(r"加减法|加法|减法|加减运算", text):
            return False
        if not _qualifiers_match(target, text, (("进位", "不进位"), ("退位", "不退位"))):
            return False
        # Addition and subtraction each need their own evidence, even under one standard.
        for term in ("加法", "减法", "连加", "连减", "加减混合"):
            if term in target and term not in text:
                return False
        if any(term in target and term not in text for term in ("口算", "笔算", "求和", "求差")):
            return False
        if any(term not in text for term in re.findall(r"被减数|减数|加数", target)):
            return False
        if any(
            term in target and term not in text
            for term in ("求被减数", "求减数", "求加数", "剩余", "剩下", "还剩")
        ):
            return False
        application = r"解决.{0,8}(?:实际|生活|简单|数学)?问题|应用题"
        if concept.endswith("-application") or re.search(r"应用|解决.{0,8}问题", target):
            return bool(re.search(application, text))
        return bool(re.search(r"计算|运算|口算|笔算|算理", text))
    if concept == "math-triangle-counting":
        if any(term in target and term not in text for term in ("重叠", "组合", "复合")):
            return False
        return bool(re.search(r"(?:数出|计数|数一数).{0,20}三角形|三角形.{0,8}(?:个数|数量)", text))
    if concept in {"math-multiplication", "math-division"}:
        term = "乘法" if concept == "math-multiplication" else "除法"
        qualifiers = ("乘法口诀", "表内乘法", "有余数", "平均分")
        return term in text and all(term not in target or term in text for term in qualifiers)
    if concept == "pinyin-nasal":
        return (
            "鼻韵母" in text
            and all(term not in target or term in text for term in ("前鼻韵母", "后鼻韵母"))
            and _specific_terms_match(target, text, ("汉语拼音", "前鼻韵母", "后鼻韵母", "鼻韵母"))
        )
    if concept == "chinese-radicals":
        return bool(re.search(r"偏旁|部首", text)) and _specific_terms_match(
            target, text, ("偏旁部首", "偏旁", "部首", "汉字")
        )
    if concept == "english-phonics":
        return bool(re.search(r"自然拼读|\bphonics\b", text)) and _specific_terms_match(
            target, text, ("自然拼读", "phonics", "规则", "拼读", "单词")
        )
    if concept == "english-noun-plural":
        return (
            bool(re.search(r"名词.{0,3}复数|\bplural nouns?\b", text))
            and _qualifiers_match(target, text, (("规则", "不规则"), ("regular", "irregular")))
            and _specific_terms_match(
                target,
                text,
                ("名词的复数", "名词复数", "plural nouns", "plural noun", "变化", "形式"),
            )
        )
    return False
