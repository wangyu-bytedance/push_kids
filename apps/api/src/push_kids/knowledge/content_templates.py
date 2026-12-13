"""Knowledge template validation and comparison for EDU-CONTRACTS-02."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections.abc import Collection, Mapping, Sequence

from pydantic import TypeAdapter

from push_kids.knowledge.content_contracts import (
    Content,
    ContentView,
    General,
    Hanzi,
    Math,
    Poem,
    PoemLine,
    Point,
    Sentence,
    SummaryFallback,
    TargetProposal,
    Word,
    validate_plain_text,
)
from push_kids.knowledge.identity import is_grammar_task

_CONTENT: TypeAdapter[Content] = TypeAdapter(Content)
# A new DTO alone must not enable a new writer.
_TEMPLATES = {
    ("hanzi", 1): Hanzi,
    ("word", 1): Word,
    ("sentence", 1): Sentence,
    ("math", 1): Math,
    ("poem", 1): Poem,
    ("general", 1): General,
}
MAX_PART_BYTES = 48 * 1024


def _plain_text(value: object) -> None:
    if isinstance(value, str):
        validate_plain_text(value)
    elif isinstance(value, list):
        for item in value:
            _plain_text(item)
    elif isinstance(value, dict):
        for item in value.values():
            _plain_text(item)


def _set(values: Sequence[str]) -> list[str]:
    return sorted({unicodedata.normalize("NFC", v) for v in values}, key=str.encode)


def validate_content(data: object) -> Content:
    """Validate one complete, reassembled template before comparing or splitting it."""
    # A frozen DTO can still contain mutable arrays. Check and detach their current values.
    content = _CONTENT.validate_python(data.model_dump() if isinstance(data, Content) else data)
    if type(content) is not _TEMPLATES.get((content.kind, content.template_version)):
        raise ValueError("内容版本不支持")
    _plain_text(content.model_dump())
    if isinstance(content, Poem) and content.lines and content.lines[0].line_no != 1:
        raise ValueError("诗行顺序不连续")
    if isinstance(content, Math) and set(_set(content.visible_edges)).intersection(
        _set(content.unknown_edges)
    ):
        raise ValueError("图形证据冲突")
    return content


def _math_ready(content: Math) -> bool:
    if not content.objects or not content.relations or content.unknown_edges:
        return False
    if (
        content.representation == "图示" or content.visible_edges or content.diagram_source_ids
    ) and (not content.diagram_source_ids or not content.visible_edges):
        return False
    if content.problem_family in {"鸡兔同笼", "相遇", "相遇问题", "追及", "追及问题"}:
        if not content.conditions:
            return False
        if content.problem_family == "鸡兔同笼" and len(_set(content.relations)) < 2:
            return False
    if content.problem_family in {"数三角形", "三角形计数", "数线段", "线段计数"}:
        return bool(content.diagram_source_ids and content.visible_edges and content.conditions)
    return True


def same_observed_points(left: Sequence[Point], right: Sequence[Point]) -> bool:
    """Compare actual support per registered point without reordering either input."""
    if len(left) != len(right) or len(left) > 20:
        return False

    def index(points: Sequence[Point]):
        facts = {}
        for p in points:
            key = (p.code, p.support_group)
            sources = frozenset(p.source_ids)
            if key in facts or not 1 <= len(sources) <= 20 or len(sources) != len(p.source_ids):
                return None
            facts[key] = (p.name, p.rule, sources)
        return facts

    registered = index(left)
    return registered is not None and registered == index(right)


def _nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value)


_WORD_ACTION = re.compile(
    r"(?:认识|学习|理解|掌握|解释|写出|读出|说出|认读|朗读|听写|拼写|翻译|默写|拼读|"
    r"辨析|释义|(?i:spell|read|define|translate)\b)"
)
_WORD_FOCUS = re.compile(r"词义|释义|含义|意思|中文意思|中文释义|中文|拼写|发音|读音")
_LATIN_WORD = r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’-][A-Za-zÀ-ÖØ-öø-ÿ]+)*"


def _lexical_claim(goal: str) -> tuple[str, str, str, set[str]] | None:
    """Parse an instruction and an affirmative lexical entry without proposal fields."""
    text = _nfc(goal).strip().removesuffix("。").strip()
    instruction = _WORD_ACTION.match(text)
    action = instruction[0] if instruction else ""
    text = text[len(action) :].lstrip()
    label = re.match(r"词组|短语|单词|词语|词汇", text) or _WORD_FOCUS.match(text)
    heading = label[0] if label else ""
    text = text[len(heading) :].lstrip(" ：:")
    # Only an explicit phrase entry establishes a multi-token boundary here.
    if heading in ("词组", "短语"):
        head = re.match(rf"{_LATIN_WORD}(?: +{_LATIN_WORD})+", text)
    else:
        head = re.match(_LATIN_WORD, text)
    language = "en" if head else "zh"
    if head is None:
        # In a Chinese entry the script does not itself separate headword and gloss.
        head = re.match(r"[\u3400-\u9fff]{2,}(?=[：:（(=])", text)
    if not head:
        return None
    lemma = head[0]
    rest = text[len(lemma) :].strip()
    focus = _WORD_FOCUS.match(rest.removeprefix("的"))
    relation = focus[0] if focus else ""
    if relation:
        rest = rest.removeprefix("的")[len(relation) :].strip()

    # Resolve predicate polarity before extracting the gloss. A lexical adjective
    # inside a delimited gloss (e.g. 不快乐) is not the polarity of the assertion.
    pair = re.fullmatch(r"（([^（）]+)）|\(([^()]+)\)", rest)
    if pair:
        sense = pair[1] or pair[2]
    else:
        predicate = re.match(r"(?:并不?|不)?(?:是|为|指|表示)|并非|[：:=]", rest)
        if predicate:
            if predicate[0] not in {"是", "为", "指", "表示", "：", ":", "="}:
                return None
            rest = rest[len(predicate[0]) :].strip()
        elif not action or not (relation or _WORD_FOCUS.fullmatch(heading)):
            return None
        sense = rest
    if not re.fullmatch(rf"[\u3400-\u9fff]+|{_LATIN_WORD}", sense):
        return None
    actions = {action, action + heading} if action else {relation}
    if not action and not relation:
        return None
    return language, lemma, sense, actions


def _word_task(content: Word, target: TargetProposal) -> bool:
    claim = _lexical_claim(target.goal)
    if not claim or content.sense is None or content.proper_name is None:
        return False
    language, lemma, sense, actions = claim
    context = "\n".join(
        [
            target.boundary,
            *target.conditions,
            *(p.name for p in target.focus),
            *(p.rule for p in target.focus),
        ]
    )
    return (
        target.action in actions
        and (language, lemma, sense) == (content.language, _nfc(content.lemma), _nfc(content.sense))
        and _nfc(target.object) == lemma
        and all(t in target.goal for t in target.conditions)
        and not is_grammar_task(target.object, target.action, context, target.goal)
    )


def word_target_supported(content: Word, target: TargetProposal, quotes: Sequence[str]) -> bool:
    """Caller supplies verified quotes from one question, including the actual task."""
    return target_supported(content, target, quotes)


def _sentence_task(content: Sentence, target: TargetProposal) -> bool:
    if _set(content.conditions) != _set(target.conditions):
        return False
    if (
        content.language == "en"
        and re.search(r"[A-Za-z]", target.object)
        and target.object not in content.canonical_pattern
        and target.object not in (content.sentence or "")
    ):
        return False
    task = "\n".join((target.object, target.action, target.goal))
    form = "\n".join((content.function, content.canonical_pattern, content.sentence or ""))
    cues = (
        (r"许可|允许|请求|(?<![A-Za-z])Can I\b", r"能力|(?<![A-Za-z])I can\b")
        if content.language == "en"
        else (r"扩句|扩写", r"连词成句|组句|排列词语|组成通顺的句子")
    )
    requested = {cue for cue in cues if re.search(cue, task)}
    provided = {cue for cue in cues if re.search(cue, form)}
    if requested or provided:
        return len(requested) == 1 and requested == provided
    return content.function in task or content.canonical_pattern in task


def _math_task(content: Math, target: TargetProposal) -> bool:
    if _set(content.conditions) != _set(target.conditions):
        return False
    task = target.goal
    if (
        target.object not in target.goal
        or target.action not in target.goal
        or target.object not in (content.problem_family, *content.objects, "".join(content.objects))
    ):
        return False
    directions = {"相向": "相遇", "同向": "追及"}
    if any(term in task for term in (*directions, *directions.values())):
        return any(
            direction in task
            and family in task
            and direction in content.conditions
            and content.problem_family in (family, family + "问题")
            and all(r in (family, direction + family, "匀速") for r in content.relations)
            and all(c in task for c in content.conditions)
            for direction, family in directions.items()
        )
    families = (
        ("数三角形", "三角形计数"),
        ("数线段", "线段计数"),
        ("鸡兔同笼",),
    )
    requested = {terms for terms in families if any(term in task for term in terms)}
    if requested:
        return len(requested) == 1 and any(
            term in content.problem_family for term in next(iter(requested))
        )
    return content.problem_family in task or target.object in content.objects


def _general_task(content: General, target: TargetProposal) -> bool:
    """Recognize a concrete other task before considering the proposal's type label."""
    goal = target.goal
    if (content.goal, content.boundary) != (goal, target.boundary) or not all(
        c in goal for c in target.conditions
    ):
        return False
    proverb = re.fullmatch(
        r"(理解|解释|说出)(谚语|俗语)[：:]?[“「]?([\u3400-\u9fff，、]{2,}?)[”」]?(?:的含义|的意思)?。?",
        goal,
    )
    if proverb:
        return target.action == proverb[1] and target.object in (
            proverb[2],
            proverb[3],
            proverb[2] + proverb[3],
        )
    ordering = re.fullmatch(
        r"(?:将|把)?(课文句段|句段|短文|课文段落|段落)(按(?:时间|因果|事情发展)(?:关系|顺序)?)(排序|整理)",
        goal,
    )
    if ordering:
        return target.object == ordering[1] and target.action in (
            ordering[3],
            ordering[2] + ordering[3],
        )
    return False


def _character_actions(text: str, character: str) -> set[str]:
    """Return actions only for a whole affirmative instruction on a single character."""
    action = r"认读|认识|识读|朗读|拼读|读写|读|书写|听写|默写|抄写|写|组词|笔顺|认"
    task = re.fullmatch(
        rf"(?:请|练习|学习)?({action})(?:(?:并|和|及|、|再)({action}))?"
        r"\s*(?:汉字|生字)?[「“‘]?([\u3400-\u9fff])[」”’]?[。！]?",
        text,
    )
    if not task or task[3] != character:
        return set()
    return {task[1], task[2]} if task[2] else {task[1]}


def target_matches_content(content: Content, target: TargetProposal) -> bool:
    """Check the teaching task before deriving any key. No evidence or permission is granted."""
    # Draft overlays use model_copy, which does not validate updates. Always run
    # the complete DTO contract, including nested point ownership and text rules.
    try:
        target = TargetProposal.model_validate(target.model_dump(warnings=False))
    except (ValueError, TypeError, AttributeError):
        return False
    if content.kind != target.kind:
        return False
    if re.match(r"\s*(?:不要求|不要|不用|无需|不必|禁止|请勿|do not\b|don't\b)", target.goal, re.I):
        return False
    if isinstance(content, Hanzi):
        return (
            target.action in _character_actions(target.goal, content.character)
            and target.object == content.character
            and (not content.observed_actions or target.action in content.observed_actions)
        )
    if isinstance(content, Word):
        return _word_task(content, target)
    if isinstance(content, Poem):
        task = re.fullmatch(
            r"(?:请|练习|学习)?(背诵|朗读|诵读|默写|补写|补全|补句|理解|赏析|背默|熟读)"
            r"\s*(?:古诗|诗歌)?(?:《([^《》\n]+)》|([\u3400-\u9fff·]+?))"
            r"(?:的?(?:全文|全诗|节选|(?:第|前|后)[一二两三四五六七八九十百0-9]+[句行段]))?[。！]?",
            target.goal,
        )
        return (
            task is not None
            and task[1] == target.action
            and (task[2] or task[3]) == content.title
            and target.object in (content.title, f"《{content.title}》")
        )
    if isinstance(content, Sentence):
        return _sentence_task(content, target)
    if isinstance(content, Math):
        return _math_task(content, target)
    return _general_task(content, target)


def _poem_lines_supported(poem: Poem, goal: str, sources: Mapping[str, tuple[str, str]]) -> bool:
    if not poem.lines:
        return all(quote == goal for _, quote in sources.values())
    # The current projection carries no independent ordering between source IDs.
    # Prove the whole contiguous passage within each cited source, never by
    # concatenating unrelated quotes in the order supplied by the proposal.
    cited = set(poem.lines[0].source_ids)
    if not cited or any(set(line.source_ids) != cited for line in poem.lines):
        return False
    if any(quote != goal for sid, (_, quote) in sources.items() if sid not in cited):
        return False
    if {sources[s][0] for s in cited if s in sources} != {owner for owner, _ in sources.values()}:
        return False
    expected = [line.text for line in poem.lines]
    for sid in cited:
        if sid not in sources:
            return False
        original = sources[sid][1].splitlines()
        if original and original[0] == goal:
            original = original[1:]
        if poem.excerpt is False:
            if original != expected:
                return False
        elif not any(
            original[i : i + len(expected)] == expected
            for i in range(len(original) - len(expected) + 1)
        ):
            return False
    return True


def _described_edges(text: str, shape: str) -> set[str]:
    """Read explicit textual geometry only. No claim about pixels follows from a role."""
    description = text.strip().removeprefix("图示").lstrip(" ：:").removesuffix("。")
    if shape == "线段":
        line = re.fullmatch(
            r"(?:([A-Z])[─—-]+([A-Z])（线段([A-Z]{2})）|线段([A-Z]{2}))"
            r"[，,]([A-Z])[、和]([A-Z])共线",
            description,
        )
        if not line:
            return set()
        edge = line[3] or line[4]
        if line[1] and line[1] + line[2] != edge:
            return set()
        if len(set(edge)) != 2 or set(edge) != {line[5], line[6]}:
            return set()
        return {edge}
    triangle = re.fullmatch(
        r"(?:三角形([A-Z]{3})，)?边([A-Z]{2})、([A-Z]{2})、([A-Z]{2})[，,]?闭合三边",
        description,
    )
    if not triangle:
        return set()
    edges = {triangle[2], triangle[3], triangle[4]}
    vertices = set("".join(edges))
    if (
        len(vertices) != 3
        or any(len(set(e)) != 2 for e in edges)
        or len({frozenset(e) for e in edges}) != 3
        or (triangle[1] and set(triangle[1]) != vertices)
    ):
        return set()
    return edges


def _figure_task(
    content: Math, target: TargetProposal, sources: Mapping[str, tuple[str, str]]
) -> bool:
    """Every clause must be an aligned instruction or independently described geometry."""
    diagrams = set(content.diagram_source_ids)
    if not diagrams or not diagrams.issubset(sources):
        return False
    if content.problem_family not in {"数线段", "线段计数", "数三角形", "三角形计数"}:
        return False
    # A diagram and its instruction can share a quote or have separate references.
    directive = re.split(r"[。\n]", target.goal.rstrip("。！"))[-1]
    task = re.fullmatch(
        r"(以标记点为端点|以端点为界|共线时|按大小|按顺序)?数(线段|三角形)", directive
    )
    if not task or target.action != "数" or target.object != task[2]:
        return False
    relation = "共线" if task[2] == "线段" else "闭合三边"
    if (
        content.objects != [task[2]]
        or _set(content.relations) != [relation]
        or _set(content.conditions) != ([task[1]] if task[1] else [])
    ):
        return False
    described: dict[str, set[str]] = {qid: set() for qid in target.question_ids}
    for sid, (qid, quote) in sources.items():
        if sid not in diagrams:
            if quote not in (target.goal, directive):
                return False
            continue
        material = quote.rstrip("。！")
        if material.endswith(directive):
            material = material.removesuffix(directive).rstrip()
        observed = _described_edges(material, task[2])
        if not observed:
            return False
        described[qid].update(observed)
    return all(edges == set(content.visible_edges) for edges in described.values())


def _direct_task(content: Content, target: TargetProposal, quotes: Sequence[str]) -> bool:
    terms = (target.object, target.action, *target.conditions)
    if not all(term in target.goal for term in terms):
        return False
    if isinstance(content, Poem):
        return any(q.splitlines()[:1] == [target.goal] for q in quotes)
    if isinstance(content, Hanzi):
        actions = set()
        for quote in quotes:
            supported = _character_actions(quote, content.character)
            if not supported:
                return False
            actions.update(supported)
        return (
            set(content.observed_actions) | _character_actions(target.goal, content.character)
        ) <= actions
    if target.goal not in quotes:
        return False
    # A different instruction cannot be ignored just because one quote matches.
    if (not isinstance(content, Math) or not content.diagram_source_ids) and any(
        q != target.goal for q in quotes
    ):
        return False
    if isinstance(content, Math):
        if not _math_ready(content):
            return False
        if content.diagram_source_ids:
            # Only reachable after checking all designated evidence in _figure_task.
            return True
        facts = (*content.objects, *content.relations, *content.conditions)
        if not all(any(fact in q for q in quotes) for fact in facts):
            return False
        if content.problem_family in {"相遇", "相遇问题", "追及", "追及问题"}:
            motion = re.fullmatch(
                r"(求解|求路程|求时间|求速度)([\u3400-\u9fffA-Za-z]+?)(相向相遇|同向追及)(?:问题)?",
                target.goal,
            )
            if not motion:
                return False
            return (
                motion[1] == target.action
                and motion[2] == target.object == "".join(content.objects)
                and _set(content.conditions) == [motion[3][:2]]
                and _set(content.relations) in ([motion[3]], [motion[3][2:]])
                and all(q == target.goal for q in quotes)
            )
    return True


def target_supported(
    content: Content,
    target: TargetProposal,
    target_sources: Mapping[str, tuple[str, str]] | Sequence[str],
) -> bool:
    """Check already authorized evidence. Preserve the physical edge of every poem line."""
    if not target_matches_content(content, target):
        return False
    if not isinstance(target_sources, (Mapping, Sequence)) or not 1 <= len(target_sources) <= 20:
        return False
    if isinstance(target_sources, Mapping):
        if set(target_sources) != set(target.source_ids):
            return False
        grouped: dict[str, list[str]] = {}
        for ref in target_sources.values():
            if not isinstance(ref, tuple) or len(ref) != 2:
                return False
            qid, quote = ref
            if (
                not isinstance(qid, str)
                or not isinstance(quote, str)
                or not quote.strip()
                or len(quote) > 300
            ):
                return False
            grouped.setdefault(qid, []).append(quote)
        if set(grouped) != set(target.question_ids):
            return False
        if isinstance(content, Poem) and not _poem_lines_supported(
            content, target.goal, target_sources
        ):
            return False
        if (
            isinstance(content, Math)
            and content.diagram_source_ids
            and not _figure_task(content, target, target_sources)
        ):
            return False
    else:
        # A local quote-only comparison cannot attest line ownership or multiple questions.
        if (
            isinstance(target_sources, str)
            or len(target.question_ids) != 1
            or len(target.source_ids) != 1
            or len(target_sources) != 1
            or (isinstance(content, Poem) and content.lines)
            or (isinstance(content, Math) and content.diagram_source_ids)
            or any(not isinstance(q, str) or not q.strip() or len(q) > 300 for q in target_sources)
        ):
            return False
        grouped = {target.question_ids[0]: list(target_sources)}
    return all(_direct_task(content, target, quotes) for quotes in grouped.values())


def semantic_key(
    subject_name: str,
    content: Content,
    *,
    target: TargetProposal | None = None,
    unknown_fields: Collection[str] = (),
) -> str | None:
    """Compare verified facts only. Authorization and definition binding stay with the caller."""
    content = validate_content(content)
    if target is not None and target.kind != content.kind:
        raise ValueError("目标与内容类型不符")
    if target is not None and not target_matches_content(content, target):
        return None
    unknown = set(unknown_fields)
    parts: list[object]
    if isinstance(content, Hanzi):
        if subject_name != "语文":
            return None
        parts = [content.character]
    elif isinstance(content, Word):
        if (
            content.sense is None
            or content.proper_name is None
            or "part_of_speech" in unknown
            or subject_name != ("英语" if content.language == "en" else "语文")
        ):
            return None
        parts = [
            content.language,
            content.lemma,
            content.sense,
            content.part_of_speech,
            content.proper_name,
        ]
    elif isinstance(content, Poem):
        if (
            subject_name != "语文"
            or content.author is None
            or content.text_version is None
            or "work_part" in unknown
        ):
            return None
        parts = [content.title, content.author, content.work_part, content.text_version]
    elif isinstance(content, Sentence):
        if "conditions" in unknown or subject_name != (
            "英语" if content.language == "en" else "语文"
        ):
            return None
        parts = [
            content.language,
            content.function,
            content.canonical_pattern,
            _set(content.conditions),
        ]
    elif isinstance(content, Math):
        if (
            subject_name != "数学"
            or target is None
            or not _math_ready(content)
            or unknown.intersection({"objects", "relations", "conditions", "unknown_edges"})
        ):
            return None
        parts = [
            content.problem_family,
            _set(content.objects),
            _set(content.relations),
            _set(content.conditions),
            target.action,
        ]
    else:
        if target is None or "conditions" in unknown:
            return None
        parts = [
            target.object,
            target.action,
            _set(target.conditions),
            target.goal,
            target.boundary,
        ]
    raw = json.dumps(
        ["edu-sem-2", subject_name, content.kind, parts], ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(unicodedata.normalize("NFC", raw).encode()).hexdigest()


def compatible_poem_texts(contents: Sequence[Poem]) -> bool:
    """Check one bounded identity group. Never infer missing lines or hash them into identity."""
    if not 1 <= len(contents) <= 400:
        return False
    identity = semantic_key("语文", contents[0])
    if identity is None:
        return False
    full: tuple[str, ...] | None = None
    fragments: list[tuple[str, ...]] = []
    for work in contents:
        if not isinstance(work, Poem) or semantic_key("语文", work) != identity:
            return False
        if not work.lines:
            continue
        lines = tuple(_nfc(line.text) for line in work.lines)
        if work.excerpt is False:
            if full is not None and full != lines:
                return False
            full = lines
        else:
            fragments.append(lines)
    if full is None:
        return True
    return all(
        any(full[start : start + len(fragment)] == fragment for start in range(len(full)))
        for fragment in fragments
    )


def content_parts(
    content: Content,
    *,
    content_id: str,
    revision: int,
    source_ids: Collection[str],
    points: Sequence[Point] = (),
    unknown_fields: Sequence[str] = (),
    unasked_fields: Sequence[str] = (),
) -> tuple[ContentView, ...]:
    """Make an immutable view from a server-validated menu of source IDs."""
    content = validate_content(content)
    if not source_ids or not 1 <= len(source_ids) <= 20:
        raise ValueError("缺少可核对的来源")
    for field in (*unknown_fields, *unasked_fields):
        if field not in type(content).model_fields or getattr(content, field) not in (None, []):
            raise ValueError("未决字段与内容不一致")
    refs = {s for p in points for s in p.source_ids}
    if isinstance(content, Hanzi):
        refs.update(content.confusable_source_ids)
    if isinstance(content, Poem):
        refs.update(s for line in content.lines for s in line.source_ids)
    if isinstance(content, Math):
        refs.update(content.diagram_source_ids)
    if not refs.issubset(source_ids):
        raise ValueError("来源不属于当前目标")
    if len(points) > 20 or len({(p.code, p.support_group) for p in points}) != len(points):
        raise ValueError("考点超限或证据组重复")
    envelope = dict(
        content_id=content_id,
        observed_points=[p.model_dump() for p in points],
        content_revision=revision,
        read_only=False,
        issue="missing_material" if unknown_fields else None,
        unknown_fields=list(unknown_fields),
        unasked_fields=list(unasked_fields),
    )
    _plain_text(envelope)
    if not isinstance(content, Poem) or not content.lines:
        return (ContentView.model_validate(dict(envelope, content=content, part=1, part_count=1)),)

    # Reserve two digits for the maximum legal part number and count. Never cut a line.
    base = content.model_dump(exclude={"lines"})
    empty = dict(envelope, content=dict(base, lines=[]), part=80, part_count=80)
    budget = MAX_PART_BYTES - len(_encode(empty))
    chunks: list[list[dict]] = [[]]
    size = 0
    for line in content.lines:
        row = line.model_dump()
        cost = len(_encode(row))
        if cost > budget:
            raise ValueError("needs_split")
        if size + cost > budget:
            chunks.append([])
            size = 0
        chunks[-1].append(row)
        size += cost + 1
    return tuple(
        ContentView.model_validate(
            dict(envelope, content=dict(base, lines=chunk), part=index, part_count=len(chunks))
        )
        for index, chunk in enumerate(chunks, 1)
    )


def _encode(data: object) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()


def read_content_view(data: dict, *, safe_summary: str | None = None) -> ContentView:
    """Only a separately verified summary may survive an unsupported version."""
    raw = data.get("content")
    if isinstance(raw, dict):
        kind, version = raw.get("kind"), raw.get("template_version")
        if kind == "summary_only" or (
            isinstance(kind, str)
            and type(version) is int
            and version > 0
            and (kind, version) not in _TEMPLATES
        ):
            _plain_text(safe_summary)
            return ContentView.model_validate(
                dict(
                    content_id=data.get("content_id"),
                    content_revision=data.get("content_revision"),
                    content=SummaryFallback(kind="summary_only", summary=safe_summary),
                    observed_points=[],
                    read_only=True,
                    issue="unsupported_scope",
                    unknown_fields=[],
                    unasked_fields=[],
                    part=data.get("part"),
                    part_count=data.get("part_count"),
                )
            )
    view = ContentView.model_validate(data)
    _plain_text(view.model_dump())
    return view


def reassemble_content(parts: Sequence[ContentView]) -> Content:
    """Recheck ordered internal fragments without creating an oversized wire view."""
    if not 1 <= len(parts) <= 80:
        raise ValueError("内容片数量无效")
    head = read_content_view(parts[0].model_dump())
    if head.part != 1 or head.part_count != len(parts) or head.read_only:
        raise ValueError("内容片不完整或只读")
    if isinstance(head.content, SummaryFallback):
        raise ValueError("摘要不支持完整读取")
    if len(parts) == 1:
        return validate_content(head.content)
    if not isinstance(head.content, Poem):
        raise ValueError("此类型不支持分片")
    metadata = head.model_dump(exclude={"part", "content", "observed_points"})
    work = head.content.model_dump(exclude={"lines"})
    lines: list[PoemLine] = []
    for number, item in enumerate(parts, 1):
        current = head if number == 1 else read_content_view(item.model_dump())
        if (
            current.part != number
            or current.model_dump(exclude={"part", "content", "observed_points"}) != metadata
            or not same_observed_points(head.observed_points, current.observed_points)
            or not isinstance(current.content, Poem)
            or current.content.model_dump(exclude={"lines"}) != work
            or not current.content.lines
            or len(lines) + len(current.content.lines) > 80
        ):
            raise ValueError("内容片与原版本不一致")
        lines.extend(current.content.lines)
    return validate_content(dict(work, lines=lines))
