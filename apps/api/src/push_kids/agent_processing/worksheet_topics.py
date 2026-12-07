"""Closed public search vocabulary for review worksheets.

Only these constants may enter a search request. A family-authored title is used
for local matching and never copied to the search payload.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PublicTopic:
    key: str
    subject: str
    term: str
    title_pattern: re.Pattern[str]


PUBLIC_TOPICS = (
    PublicTopic(
        "fraction_compare",
        "数学",
        "小学数学 同分母分数大小比较 练习题",
        re.compile(
            r"同分母.{0,10}(?:分数.{0,8})?(?:比较|大小)|分数.{0,8}(?:比较|大小).{0,8}同分母"
        ),
    ),
    PublicTopic(
        "radical_dictionary",
        "语文",
        "小学语文 按部首查字典 练习题",
        re.compile(r"(?:部首查字|按部首查字典|部首检字)"),
    ),
    PublicTopic(
        "plural_nouns",
        "英语",
        "小学英语 名词复数 练习题",
        re.compile(r"(?:名词.{0,4}复数|复数名词|plural nouns?)", re.IGNORECASE),
    ),
)


def match_public_topic(subject: str, title: str) -> PublicTopic | None:
    return next(
        (
            topic
            for topic in PUBLIC_TOPICS
            if subject == topic.subject and topic.title_pattern.search(title)
        ),
        None,
    )
