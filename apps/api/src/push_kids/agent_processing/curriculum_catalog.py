"""Versioned public vocabulary for the primary curriculum search boundary."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

CATALOG_REVISION = "primary-cn-20261213-01"
VOLUMES = ("上册", "下册")
GRADES = tuple(f"{number}年级" for number in "一二三四五六")
SUBJECTS = frozenset({"语文", "数学", "英语"})


@dataclass(frozen=True)
class PublicConcept:
    subject: str
    query: str
    aliases: tuple[str, ...]
    canonical: str | None = None
    rename_from: tuple[str, ...] = ()
    character_scope: bool = False


# These are search terms, not assertions about what any grade or edition teaches.
CONCEPTS = {
    "pinyin-ai-ei-ui": PublicConcept(
        "语文",
        "复韵母 ai ei ui",
        ("ai ei ui",),
        "复韵母 ai、ei、ui",
        ("ai ei ui", "复韵母 ai ei ui", "韵母 ai ei ui"),
    ),
    "pinyin-vowel-chart": PublicConcept(
        "语文", "汉语拼音 韵母表", ("韵母表", "韵母分类", "韵母分组")
    ),
    "pinyin-nasal": PublicConcept("语文", "前鼻韵母 后鼻韵母", ("前鼻韵母", "后鼻韵母", "鼻韵母")),
    "pinyin-tone": PublicConcept(
        "语文", "汉语拼音 声调", ("声调", "标调", "四声", "第一声", "第二声", "第三声", "第四声")
    ),
    "chinese-small-boat": PublicConcept(
        "语文", "小小的船 识字 课后词语", ("小小的船",), character_scope=True
    ),
    "chinese-character-reading": PublicConcept(
        "语文",
        "识字表",
        ("识字表", "生字", "识字", "认读"),
        character_scope=True,
    ),
    "chinese-character-writing": PublicConcept(
        "语文",
        "写字表",
        ("写字表", "写字", "书写", "笔顺"),
        character_scope=True,
    ),
    "chinese-radicals": PublicConcept("语文", "偏旁部首", ("偏旁部首", "偏旁", "部首")),
    "chinese-punctuation": PublicConcept("语文", "标点符号", ("标点符号", "引号", "顿号")),
    "chinese-rhetoric": PublicConcept("语文", "修辞手法", ("修辞", "比喻", "拟人", "排比")),
    "math-number-place": PublicConcept(
        "数学", "位值 数位", ("数位", "位值", "个位和十位", "计数单位")
    ),
    "math-number-sequence": PublicConcept(
        "数学", "数的顺序", ("数序", "数的顺序", "按顺序填数", "顺序排列整数")
    ),
    "math-number-ordinal": PublicConcept(
        "数学", "事物的顺序", ("序数", "第几个", "几和第几", "数的位置和序号")
    ),
    "math-number-comparison": PublicConcept(
        "数学",
        "数的大小",
        ("数的比较", "数的大小", "整数大小", "比较整数", "比较大小", "整数符号比较"),
    ),
    "math-add-subtract": PublicConcept(
        "数学", "加减法", ("加减法", "加减运算", "加减混合", "进位加法", "退位减法", "加法", "减法")
    ),
    "math-add-subtract-application": PublicConcept(
        "数学", "加减法解决问题", ("加减应用", "加减法解决问题", "加减法应用题")
    ),
    "math-triangle-counting": PublicConcept(
        "数学", "数三角形", ("数三角形", "三角形个数", "三角形的个数", "三角形计数")
    ),
    "math-multiplication": PublicConcept("数学", "乘法", ("乘法", "乘法口诀")),
    "math-division": PublicConcept("数学", "除法", ("除法", "平均分")),
    "math-operation-order": PublicConcept(
        "数学", "四则混合运算", ("四则混合运算", "混合运算", "运算顺序")
    ),
    "math-length": PublicConcept("数学", "长度单位", ("长度单位", "厘米", "毫米", "分米")),
    "math-area": PublicConcept("数学", "面积", ("面积", "平方米", "平方厘米")),
    "math-fraction": PublicConcept("数学", "分数", ("分数", "分子", "分母", "通分", "约分")),
    "math-decimal": PublicConcept("数学", "小数", ("小数", "小数点")),
    "math-percentage": PublicConcept("数学", "百分数", ("百分数", "百分率", "百分比")),
    "math-ratio": PublicConcept("数学", "比和比例", ("比和比例", "比的意义", "比例")),
    "math-equation": PublicConcept("数学", "简易方程", ("方程", "等式的性质")),
    "math-volume": PublicConcept("数学", "体积", ("体积", "容积")),
    "math-statistics": PublicConcept("数学", "统计图", ("统计图", "统计表", "平均数")),
    "english-alphabet": PublicConcept("英语", "字母表 alphabet", ("字母表", "alphabet")),
    "english-phonics": PublicConcept(
        "英语", "字母与读音 自然拼读 phonics", ("自然拼读", "phonics")
    ),
    "english-noun-plural": PublicConcept(
        "英语",
        "名词复数 plural nouns",
        ("名词复数", "名词的复数", "可数名词复数", "plural nouns", "count nouns", "plurals"),
        "名词复数",
        ("名词复数", "名词的复数", "可数名词复数", "plural nouns"),
    ),
    "english-present-simple": PublicConcept(
        "英语", "一般现在时 present simple", ("一般现在时", "present simple")
    ),
    "english-present-continuous": PublicConcept(
        "英语", "现在进行时 present continuous", ("现在进行时", "present continuous")
    ),
    "english-past-simple": PublicConcept(
        "英语", "一般过去时 past simple", ("一般过去时", "past simple")
    ),
    "english-comparison": PublicConcept(
        "英语", "形容词比较级 comparative adjectives", ("形容词比较级", "比较级", "comparative")
    ),
}


@dataclass(frozen=True)
class PublicEdition:
    subject: str
    book: str
    label: str
    aliases: tuple[str, ...]
    publisher: str
    start: str | None = None


EDITIONS = {
    "chinese-national": PublicEdition(
        "语文", "小学语文", "统编", ("统编", "部编", "人教版"), "www.pep.com.cn"
    ),
    "math-pep": PublicEdition("数学", "小学数学", "人教版", ("人教版",), "www.pep.com.cn"),
    "math-bnu": PublicEdition("数学", "小学数学", "北师大版", ("北师大版",), "www.bnupg.com"),
    "math-jiangsu": PublicEdition("数学", "小学数学", "苏教版", ("苏教版",), "www.1088.com.cn"),
    "english-pep": PublicEdition(
        "英语", "小学英语", "人教PEP版", ("人教PEP版", "PEP"), "www.pep.com.cn", "三年级"
    ),
    "english-pep-first": PublicEdition(
        "英语", "小学英语", "人教新起点", ("新起点", "人教版一年级起点"), "www.pep.com.cn", "一年级"
    ),
    "english-fltrp-first": PublicEdition(
        "英语",
        "英语（新标准）",
        "外研版一年级起点",
        ("外研版", "英语新标准"),
        "www.fltrp.com",
        "一年级",
    ),
    "english-fltrp-third": PublicEdition(
        "英语",
        "英语（新标准）",
        "外研版三年级起点",
        ("外研版", "英语新标准"),
        "www.fltrp.com",
        "三年级",
    ),
}

EDUCATION_HOSTS = frozenset({"www.moe.gov.cn", "hudong.moe.gov.cn", "basic.smartedu.cn"})
REFERENCE_HOSTS = {
    "dictionary.cambridge.org": frozenset({"英语"}),
    "learnenglish.britishcouncil.org": frozenset({"英语"}),
}
_START_LABELS = {
    "一年级": ("一年级起点", "一年级起始", "一起点"),
    "三年级": ("三年级起点", "三年级起始", "三起点"),
}
_UNSUPPORTED_GRADE = re.compile(r"(?:初[中一二三]|高[中一二三]|[七八九十]年级|大学|学前)")
_VOLUME_CONTEXT = re.compile(r"(?:[一二三四五六]年级\s*)?([上下])\s*册")
_GRADE_CONTEXT = re.compile(r"(?<![一二三四五六七八九十])[一二三四五六]年级(?!\s*起)")
_AMBIGUOUS_RELEASE = ("修订版", "新版", "旧版")
_RELEASES = ("2011年版", "2022年版", "2023年版", "2024年版", "2025年版", "2026年版")
_RELEASE_YEAR = re.compile(r"[12]\d{3}年?版")
_STANDARD_EDITION = re.compile(r"课程标准[^。；\n]{0,12}?[12]\d{3}年?版")
_PUBLISHER_MARKER = re.compile(r"[\u3400-\u9fff]{1,4}(?:出版社|教版)")
_MATERIAL_REGISTRY_WORD = {"识字表", "写字表"}
_CHARACTER = re.compile(r"[\u3400-\u9fff]")
WRITING_TERMS = ("写字", "书写", "笔顺", "笔画", "田字格", "会写")
READING_TERMS = ("识字", "认读", "字音", "读音", "偏旁", "会认", "组词", "词语", "课后练习")


def normalized(text: str) -> str:
    return " ".join(
        re.findall(r"[a-z0-9]+|[\u3400-\u9fff]", unicodedata.normalize("NFKC", text).lower())
    )


def mentions(text: str, terms: tuple[str, ...]) -> bool:
    haystack = f" {normalized(text)} "
    return any(f" {normalized(term)} " in haystack for term in terms)


@dataclass(frozen=True)
class MaterialContext:
    grade: str | None
    volume: str | None
    edition: str | None
    release: str | None
    edition_conflict: bool
    grade_conflict: bool


def edition_candidates(text: str, subject: str) -> set[str]:
    starts = {grade for grade, terms in _START_LABELS.items() if mentions(text, terms)}
    candidates = {
        key
        for key, value in EDITIONS.items()
        if value.subject == subject
        and mentions(text, value.aliases)
        and (not starts or not value.start or value.start in starts)
    }
    return candidates


def material_context(subject: str, evidence: str, profile_grade: str | None) -> MaterialContext:
    editions = edition_candidates(evidence, subject)
    volumes = {f"{value}册" for value in _VOLUME_CONTEXT.findall(evidence)}
    grades = set(_GRADE_CONTEXT.findall(evidence))
    grade_conflict = (
        len(grades) > 1 or len(volumes) > 1 or bool(_UNSUPPORTED_GRADE.search(evidence))
    )
    eligible_grade = (profile_grade or "").removeprefix("小学")
    grade = (next(iter(grades), eligible_grade) or None) if not grade_conflict else None
    release_matches = _RELEASE_YEAR.findall(_STANDARD_EDITION.sub("", evidence))
    editions_by_year = {f"{raw[:4]}年版" for raw in release_matches}
    releases = editions_by_year.intersection(_RELEASES)
    version_unclear = (
        len(editions) > 1
        or (bool(editions_by_year) and (len(editions_by_year) != 1 or not releases))
        or (not releases and mentions(evidence, _AMBIGUOUS_RELEASE))
        or (not editions and bool(_PUBLISHER_MARKER.search(evidence)))
    )
    return MaterialContext(
        grade if grade in GRADES else None,
        next(iter(volumes)) if len(volumes) == 1 else None,
        next(iter(editions)) if len(editions) == 1 else None,
        next(iter(releases)) if len(releases) == 1 else None,
        version_unclear,
        grade_conflict,
    )


@dataclass(frozen=True)
class PublicQuery:
    concept: str
    grade: str | None = None
    volume: str | None = None
    edition: str | None = None
    release: str | None = None

    def terms_and_sites(self) -> tuple[str, tuple[str, ...]]:
        concept = CONCEPTS[self.concept]
        edition = EDITIONS[self.edition] if self.edition else None
        if (
            self.grade not in (*GRADES, None)
            or self.volume not in (*VOLUMES, None)
            or self.release not in (*_RELEASES, None)
            or (self.volume is not None and self.grade is None)
            or (edition is not None and edition.subject != concept.subject)
        ):
            raise ValueError("invalid public curriculum query")
        default_edition = "统编" if concept.subject == "语文" and self.grade else ""
        parts = (
            "小学",
            self.grade or "",
            self.volume or "",
            concept.subject,
            edition.label if edition else default_edition,
            self.release or "",
            concept.query,
        )
        publishers = {
            item.publisher for item in EDITIONS.values() if item.subject == concept.subject
        }
        references = {
            host for host, subjects in REFERENCE_HOSTS.items() if concept.subject in subjects
        }
        return " ".join(part for part in parts if part), tuple(
            sorted(EDUCATION_HOSTS | publishers | references)
        )


def selected_character(concept: PublicConcept, name: str) -> str | None:
    if not concept.character_scope:
        return None
    compact = name.strip()
    if _CHARACTER.fullmatch(compact):
        return compact
    excluded = (*concept.aliases, *WRITING_TERMS, *READING_TERMS, "小小的船", "汉字", "生字", "字")
    for term in sorted(excluded, key=len, reverse=True):
        compact = compact.replace(term, "")
    letters = _CHARACTER.findall(compact.strip().removesuffix("的"))
    return letters[0] if len(letters) == 1 else None


def compatible_concept(
    concept: PublicConcept, name: str, evidence: str, context: MaterialContext
) -> bool:
    if not concept.character_scope:
        return mentions(name, concept.aliases)
    if concept.query in _MATERIAL_REGISTRY_WORD and (
        context.grade is None or selected_character(concept, name) is None
    ):
        return False
    if concept.query == "识字表":
        return not mentions(name, WRITING_TERMS)
    return mentions(f"{name} {evidence}", concept.aliases)
