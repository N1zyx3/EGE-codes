#!/usr/bin/env python3
"""Сборка статического сайта с шаблонами ЕГЭ по информатике.

Разметка шаблонов (только комментарии с # в первой колонке):

    # @title Задание 15
    # @summary Короткое описание страницы.
    # @tag делимость, побитовые операции

    # @warning Не запускайте на больших числах.
    # @note
    # Многострочное примечание с **Markdown**.
    # @end

    # @section Название раздела

Служебные строки не попадают в отображаемый и копируемый код.
"""

from __future__ import annotations

import html
import io
import os
import re
import shutil
import sys
import textwrap
import tokenize
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
STATIC = ROOT / "static"
EXCLUDED_FILES = {"main.py", "build.py"}
SITE_NAME = "ЕГЭ · Python"
DEFAULT_DESCRIPTION = (
    "Готовые Python-шаблоны для подготовки к ЕГЭ по информатике: "
    "поиск по номеру задания, подсветка синтаксиса и копирование кода."
)
CALLOUTS = {"warning", "note", "tip"}
ALLOWED = {"title", "summary", "tag", "section", "warning", "note", "tip", "end"}

DIRECTIVE_RE = re.compile(
    r"^#[ \t]*@([a-z]+)(?:[ \t]*:[ \t]*|[ \t]+|$)(.*)$", re.IGNORECASE
)
END_RE = re.compile(r"^#[ \t]*@end\b(.*)$", re.IGNORECASE)
TASK_NUMBER_RE = re.compile(r"^(\d+)(?:[-_.](\d+))?")


class AnnotationError(Exception):
    """Ошибка в разметке шаблона."""

    def __init__(self, filename: str, line: int, message: str) -> None:
        self.filename = filename
        self.line = line
        self.message = message
        super().__init__(f"{filename}:{line}: {message}")


@dataclass(frozen=True)
class SectionBlock:
    title: str
    anchor: str


@dataclass(frozen=True)
class CalloutBlock:
    kind: str
    text: str


@dataclass(frozen=True)
class CodeBlock:
    code: str
    number: int


Block = SectionBlock | CalloutBlock | CodeBlock


@dataclass
class ParsedDoc:
    title: str | None
    summary: str | None
    tags: list[str]
    blocks: list[Block]


@dataclass
class Task:
    path: Path
    slug: str
    label: str
    doc: ParsedDoc
    line_count: int

    @property
    def title(self) -> str:
        return self.doc.title or f"Задание {self.label}"

    @property
    def tags(self) -> list[str]:
        return self.doc.tags

    @property
    def code_blocks(self) -> list[CodeBlock]:
        return [block for block in self.doc.blocks if isinstance(block, CodeBlock)]

    @property
    def sections(self) -> list[SectionBlock]:
        return [block for block in self.doc.blocks if isinstance(block, SectionBlock)]


def plural_ru(number: int, one: str, few: str, many: str) -> str:
    number = abs(number)
    if number % 10 == 1 and number % 100 != 11:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def read_source(path: Path) -> str:
    for encoding in ("utf-8-sig", "cp1251"):
        try:
            text = path.read_text(encoding=encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise AnnotationError(path.name, 1, "не удалось определить кодировку файла")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def natural_key(path: Path) -> tuple[int, int, int, str]:
    match = TASK_NUMBER_RE.match(path.stem)
    if match:
        return (
            0,
            int(match.group(1)),
            int(match.group(2) or -1),
            path.name.lower(),
        )
    return (1, 0, 0, path.name.lower())


def task_label(stem: str) -> str:
    match = TASK_NUMBER_RE.match(stem)
    if not match:
        return stem
    if match.group(2):
        return f"{match.group(1)}–{match.group(2)}"
    return match.group(1)


def make_slug(stem: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-._").lower()
    return slug or "task"


def strip_comment_line(line: str) -> str:
    value = line[1:]
    if value.startswith(" "):
        value = value[1:]
    return value.rstrip()


def comment_map(source: str, filename: str, lines: list[str]) -> dict[int, tuple[str, int]]:
    """Возвращает комментарии, которые стоят на строке отдельно от кода."""
    comments: dict[int, tuple[str, int]] = {}
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                row, column = token.start
                prefix = lines[row - 1][:column]
                if not prefix.strip():
                    comments[row] = (token.string, column)
    except (tokenize.TokenError, IndentationError, SyntaxError) as exc:
        line = 1
        if exc.args and isinstance(exc.args[-1], tuple) and exc.args[-1]:
            line = int(exc.args[-1][0])
        raise AnnotationError(
            filename, line, f"не удалось разобрать Python-файл: {exc}"
        ) from exc
    return comments


def parse_document(source: str, filename: str) -> ParsedDoc:
    lines = source.splitlines()
    comments = comment_map(source, filename, lines)
    blocks: list[Block] = []
    code_lines: list[str] = []
    code_number = 0
    section_number = 0
    title: str | None = None
    summary: str | None = None
    tags: list[str] = []

    def flush_code() -> None:
        nonlocal code_lines, code_number
        while code_lines and not code_lines[0].strip():
            code_lines.pop(0)
        while code_lines and not code_lines[-1].strip():
            code_lines.pop()
        if code_lines:
            code_number += 1
            blocks.append(CodeBlock("\n".join(code_lines), code_number))
        code_lines = []

    def parse_text_block(start: int, name: str) -> tuple[str, int]:
        content: list[str] = []
        index = start
        while index < len(lines):
            raw = lines[index]
            row = index + 1
            if not raw.strip():
                content.append("")
                index += 1
                continue
            entry = comments.get(row)
            if entry is None:
                raise AnnotationError(
                    filename,
                    row,
                    f"ожидался # @end для блока @{name}, но встретилась строка кода",
                )
            _, column = entry
            if column != 0:
                raise AnnotationError(
                    filename,
                    row,
                    f"строки блока @{name} должны начинаться с # в первой колонке",
                )
            end_match = END_RE.match(raw)
            if end_match:
                extra = end_match.group(1).strip()
                if extra:
                    raise AnnotationError(
                        filename, row, "у # @end не должно быть текста после директивы"
                    )
                return textwrap.dedent("\n".join(content)).strip(), index + 1
            nested = DIRECTIVE_RE.match(raw)
            if nested:
                raise AnnotationError(
                    filename,
                    row,
                    f"блок @{name} не закрыт перед @{nested.group(1).lower()}",
                )
            content.append(strip_comment_line(raw))
            index += 1
        raise AnnotationError(
            filename, max(len(lines), 1), f'блок @{name} не закрыт; добавьте "# @end"'
        )

    index = 0
    while index < len(lines):
        raw = lines[index]
        row = index + 1
        entry = comments.get(row)
        if entry is None:
            code_lines.append(raw)
            index += 1
            continue

        comment_text, column = entry
        if column != 0:
            if DIRECTIVE_RE.match(comment_text):
                raise AnnotationError(
                    filename,
                    row,
                    "директивы должны начинаться с # в первой колонке",
                )
            code_lines.append(raw)
            index += 1
            continue

        directive = DIRECTIVE_RE.match(raw)
        if not directive:
            code_lines.append(raw)
            index += 1
            continue

        name = directive.group(1).lower()
        rest = directive.group(2).strip()

        if name == "end":
            raise AnnotationError(filename, row, "лишний # @end без открытого блока")
        if name not in ALLOWED:
            allowed = ", ".join(sorted(ALLOWED))
            raise AnnotationError(
                filename, row, f"неизвестная директива @{name}; доступны: {allowed}"
            )

        if name == "section":
            if not rest:
                raise AnnotationError(filename, row, "у @section должен быть заголовок")
            flush_code()
            section_number += 1
            blocks.append(SectionBlock(rest, f"section-{section_number}"))
            index += 1
            continue

        if name == "tag":
            if not rest:
                raise AnnotationError(filename, row, "у @tag должно быть название тега")
            for tag in rest.split(","):
                tag = tag.strip()
                if tag and tag not in tags:
                    tags.append(tag)
            index += 1
            continue

        if rest:
            value = rest
            index += 1
        else:
            value, index = parse_text_block(index + 1, name)

        if not value.strip():
            raise AnnotationError(filename, row, f"у @{name} нет текста")

        if name in CALLOUTS:
            flush_code()
            blocks.append(CalloutBlock(name, value.strip()))
        elif name == "title":
            title = value.strip()
        elif name == "summary":
            summary = value.strip()

    flush_code()
    return ParsedDoc(title=title, summary=summary, tags=tags, blocks=blocks)


def discover_tasks() -> list[Task]:
    files = [
        path
        for path in ROOT.glob("*.py")
        if path.is_file()
        and path.name not in EXCLUDED_FILES
        and not path.name.startswith(".")
    ]
    files.sort(key=natural_key)

    tasks: list[Task] = []
    used_slugs: set[str] = set()
    for path in files:
        source = read_source(path)
        doc = parse_document(source, path.name)
        slug = make_slug(path.stem)
        base_slug = slug
        suffix = 2
        while slug in used_slugs:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        used_slugs.add(slug)
        tasks.append(
            Task(
                path=path,
                slug=slug,
                label=task_label(path.stem),
                doc=doc,
                line_count=len(source.splitlines()),
            )
        )
    return tasks


FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%230969da'/%3E"
    "%3Ctext x='32' y='43' font-family='monospace' font-size='30' text-anchor='middle' "
    "fill='white'%3E%7B%7D%3C/text%3E%3C/svg%3E"
)

THEME_SCRIPT = """<script>
try {
  var theme = localStorage.getItem("ege-theme");
  if (theme === "light" || theme === "dark") {
    document.documentElement.dataset.theme = theme;
  }
} catch (error) {}
</script>"""

ICON_MOON = """<svg class="icon icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>"""
ICON_SUN = """<svg class="icon icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>"""
ICON_MENU = """<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>"""
ICON_SEARCH = """<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>"""
ICON_COPY = """<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>"""
ICON_CHECK = """<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>"""
ICON_WARNING = """<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>"""
ICON_NOTE = """<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 8h.01"/></svg>"""
ICON_TIP = """<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M12 2a7 7 0 0 0-4 12.7c.6.5 1 1.3 1 2.1V18h6v-1.2c0-.8.4-1.6 1-2.1A7 7 0 0 0 12 2Z"/></svg>"""

CALLOUT_ICONS = {"warning": ICON_WARNING, "note": ICON_NOTE, "tip": ICON_TIP}
CALLOUT_TITLES = {"warning": "Предупреждение", "note": "Примечание", "tip": "Совет"}


def plain_text(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"`([^`]*)`", r"\1", value)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_~`]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def shorten(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def render_markdown(value: str) -> str:
    if not value.strip():
        return ""

    placeholders: list[str] = []

    def stash(fragment: str) -> str:
        placeholders.append(fragment)
        return f"\x00{len(placeholders) - 1}\x00"

    text = html.escape(value, quote=True)
    text = re.sub(
        r"`([^`\n]+)`", lambda match: stash(f"<code>{match.group(1)}</code>"), text
    )

    def link(match: re.Match[str]) -> str:
        label, url = match.group(1), match.group(2)
        fragment = (
            f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'
        )
        return stash(fragment)

    text = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", link, text)
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    lines = text.split("\n")
    output: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue

        bullet = re.match(r"^\s*[-*+]\s+(.*)$", line)
        if bullet:
            items: list[str] = []
            while index < len(lines):
                match = re.match(r"^\s*[-*+]\s+(.*)$", lines[index])
                if not match:
                    break
                items.append(f"<li>{match.group(1)}</li>")
                index += 1
            output.append("<ul>" + "".join(items) + "</ul>")
            continue

        ordered = re.match(r"^\s*\d+[.)]\s+(.*)$", line)
        if ordered:
            items = []
            while index < len(lines):
                match = re.match(r"^\s*\d+[.)]\s+(.*)$", lines[index])
                if not match:
                    break
                items.append(f"<li>{match.group(1)}</li>")
                index += 1
            output.append("<ol>" + "".join(items) + "</ol>")
            continue

        paragraph = [line.strip()]
        index += 1
        while index < len(lines):
            candidate = lines[index]
            if not candidate.strip():
                break
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", candidate):
                break
            paragraph.append(candidate.strip())
            index += 1
        output.append("<p>" + "<br>".join(paragraph) + "</p>")

    result = "\n".join(output)
    for number, fragment in enumerate(placeholders):
        result = result.replace(f"\x00{number}\x00", fragment)
    return result


def render_head(title: str, description: str, root: str, highlight: bool) -> str:
    scripts = ""
    if highlight:
        scripts = (
            '<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.12.0/'
            'highlight.min.js" defer></script>\n  '
            '<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.12.0/'
            'languages/python.min.js" defer></script>'
        )
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(shorten(description, 180), quote=True)}">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#ffffff">
  <link rel="icon" href="{FAVICON}">
  {THEME_SCRIPT}
  <link rel="stylesheet" href="{root}assets/style.css">
  {scripts}
</head>"""


def render_topbar(root: str) -> str:
    return f"""<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{root}index.html" aria-label="На главную">
      <span class="brand-mark" aria-hidden="true">{{ }}</span>
      <span class="brand-text">ЕГЭ · Python</span>
    </a>
    <div class="topbar-actions">
      <button class="icon-btn theme-toggle" type="button" data-theme-toggle aria-label="Переключить тему" title="Переключить тему">
        {ICON_MOON}{ICON_SUN}
      </button>
      <button class="icon-btn menu-toggle" type="button" data-menu-toggle aria-controls="sidebar" aria-expanded="false" aria-label="Открыть меню" title="Меню">
        {ICON_MENU}
      </button>
    </div>
  </div>
</header>"""


def task_search_text(task: Task) -> str:
    parts = [task.label, task.title, task.path.name, plain_text(task.doc.summary)]
    parts.extend(task.tags)
    return " ".join(part for part in parts if part)


def render_sidebar(
    tasks: list[Task],
    current: Task | None,
    root: str,
    sections: list[SectionBlock],
    repo_url: str | None,
) -> str:
    items = []
    for task in tasks:
        active = current is not None and task.slug == current.slug
        classes = "task-link is-active" if active else "task-link"
        current_attr = ' aria-current="page"' if active else ""
        items.append(
            f"""<li data-filter-item data-search-text="{html.escape(task_search_text(task), quote=True)}">
          <a class="{classes}" href="{root}tasks/{task.slug}.html"{current_attr}>
            <span class="task-num">{html.escape(task.label)}</span>
            <span class="task-link-text">{html.escape(task.title)}</span>
          </a>
        </li>"""
        )

    page_toc = ""
    if sections:
        links = "".join(
            f'<li><a href="#{section.anchor}" data-section-link>{html.escape(section.title)}</a></li>'
            for section in sections
        )
        page_toc = f"""<section class="page-toc" aria-label="Содержание страницы">
      <p class="page-toc-title">На этой странице</p>
      <ol>{links}</ol>
    </section>"""

    repo_link = ""
    if repo_url:
        repo_link = (
            f'<a href="{html.escape(repo_url, quote=True)}" target="_blank" '
            'rel="noopener noreferrer">GitHub</a>'
        )

    count = len(tasks)
    return f"""<aside class="sidebar" id="sidebar" aria-label="Список заданий">
    <div class="search">
      {ICON_SEARCH}
      <input class="search-input" type="search" placeholder="Номер задания…" aria-label="Поиск задания по номеру" data-search autocomplete="off" spellcheck="false">
      <kbd>/</kbd>
    </div>
    <nav class="sidebar-nav" aria-label="Оглавление">
      <ol class="task-list">
        {''.join(items)}
      </ol>
      <p class="empty-search" data-search-empty hidden>Ничего не найдено</p>
    </nav>
    {page_toc}
    <div class="sidebar-foot">
      <span>{count} {plural_ru(count, 'шаблон', 'шаблона', 'шаблонов')}</span>
      {repo_link}
    </div>
  </aside>"""


def render_callout(block: CalloutBlock) -> str:
    return f"""<aside class="callout callout-{block.kind}" role="note">
  <span class="callout-icon" aria-hidden="true">{CALLOUT_ICONS[block.kind]}</span>
  <div class="callout-body">
    <p class="callout-title">{CALLOUT_TITLES[block.kind]}</p>
    {render_markdown(block.text)}
  </div>
</aside>"""


def render_copy_button(target: str) -> str:
    return f"""<button class="copy-btn" type="button" data-copy-target="{target}" aria-label="Скопировать код">
      <span class="copy-icon copy-icon-default" aria-hidden="true">{ICON_COPY}</span>
      <span class="copy-icon copy-icon-done" aria-hidden="true">{ICON_CHECK}</span>
      <span class="copy-label" aria-live="polite">Скопировать</span>
    </button>"""


def render_copy_all_button() -> str:
    return f"""<button class="btn btn-primary copy-all" type="button" data-copy-all>
      <span class="copy-icon copy-icon-default" aria-hidden="true">{ICON_COPY}</span>
      <span class="copy-icon copy-icon-done" aria-hidden="true">{ICON_CHECK}</span>
      <span class="copy-label" aria-live="polite">Скопировать весь код</span>
    </button>"""


def render_code_block(block: CodeBlock, filename: str) -> str:
    lines = len(block.code.splitlines())
    return f"""<div class="code-card">
  <div class="code-head">
    <span class="code-file">{html.escape(filename)}</span>
    <span class="code-lang">Python</span>
    <span class="code-lines">{lines} {plural_ru(lines, 'строка', 'строки', 'строк')}</span>
    {render_copy_button(f'code-{block.number}')}
  </div>
  <pre><code id="code-{block.number}" class="language-python">{html.escape(block.code, quote=False)}</code></pre>
</div>"""


def render_footer(repo_url: str | None) -> str:
    link = ""
    if repo_url:
        link = (
            f'<a href="{html.escape(repo_url, quote=True)}" target="_blank" '
            'rel="noopener noreferrer">Репозиторий на GitHub</a>'
        )
    return f"""<footer class="site-footer">
  <p>Шаблоны для ЕГЭ по информатике · сайт собирается автоматически</p>
  {link}
</footer>"""


def source_url(filename: str) -> str | None:
    repository = os.environ.get("GITHUB_REPOSITORY")
    if not repository:
        return None
    ref = os.environ.get("GITHUB_SHA", "main")
    return f"https://github.com/{repository}/blob/{ref}/{quote(filename)}"


def repository_url() -> str | None:
    repository = os.environ.get("GITHUB_REPOSITORY")
    return f"https://github.com/{repository}" if repository else None


def render_index(tasks: list[Task], repo_url: str | None) -> str:
    total_sections = sum(len(task.sections) for task in tasks)
    cards = []
    for task in tasks:
        description = shorten(
            plain_text(task.doc.summary)
            or f"Шаблон Python для задания {task.label}.",
            150,
        )
        tags = ""
        if task.tags:
            tags = (
                '<span class="task-card-tags">'
                + "".join(
                    f'<span class="tag">{html.escape(tag)}</span>' for tag in task.tags
                )
                + "</span>"
            )
        meta = f"{task.line_count} {plural_ru(task.line_count, 'строка', 'строки', 'строк')}"
        if task.sections:
            meta += (
                f" · {len(task.sections)} "
                f"{plural_ru(len(task.sections), 'раздел', 'раздела', 'разделов')}"
            )
        cards.append(
            f"""<a class="task-card" href="tasks/{task.slug}.html" data-filter-item data-search-text="{html.escape(task_search_text(task), quote=True)}">
      <span class="task-card-num">{html.escape(task.label)}</span>
      <span class="task-card-main">
        <span class="task-card-title">{html.escape(task.title)}</span>
        <span class="task-card-desc">{html.escape(description)}</span>
        <span class="task-card-meta">{meta}</span>
        {tags}
      </span>
      <span class="task-card-arrow" aria-hidden="true">→</span>
    </a>"""
        )

    if cards:
        grid = '<div class="task-grid">' + "".join(cards) + "</div>"
        no_tasks = ""
    else:
        grid = ""
        no_tasks = """<div class="empty-state">
      <p>Пока нет ни одного шаблона.</p>
      <p>Добавьте <code>.py</code>-файл в корень репозитория — сайт обновится автоматически.</p>
    </div>"""

    task_count = len(tasks)
    stats = [
        f"<span class=\"stat\"><strong>{task_count}</strong> {plural_ru(task_count, 'шаблон', 'шаблона', 'шаблонов')}</span>",
        f"<span class=\"stat\"><strong>{total_sections}</strong> {plural_ru(total_sections, 'раздел', 'раздела', 'разделов')}</span>",
        '<span class="stat">Обновляется автоматически</span>',
    ]

    head = render_head(
        "Шаблоны ЕГЭ по информатике — Python",
        DEFAULT_DESCRIPTION,
        "",
        highlight=False,
    )
    sidebar = render_sidebar(tasks, None, "", [], repo_url)
    body = f"""{head}
<body>
  <a class="skip-link" href="#content">К содержимому</a>
  {render_topbar("")}
  <div class="shell">
    {sidebar}
    <main class="content" id="content">
      <div class="content-inner">
        <section class="hero">
          <p class="eyebrow">Шаблоны для подготовки</p>
          <h1>ЕГЭ по информатике</h1>
          <p class="lead">Готовые Python-шаблоны: выберите номер задания, скопируйте код и адаптируйте его под условие задачи.</p>
          <div class="hero-stats">{''.join(stats)}</div>
          <p class="hero-hint">Быстрый поиск по номеру — клавиша <kbd>/</kbd> или <kbd>.</kbd></p>
        </section>
        <p class="list-title">Все задания</p>
        {grid}
        {no_tasks}
        <p class="empty-search empty-search-main" data-search-empty hidden>По этому номеру ничего не найдено</p>
        {render_footer(repo_url)}
      </div>
    </main>
  </div>
  <div class="sidebar-backdrop" data-sidebar-backdrop hidden></div>
  <script src="assets/app.js" defer></script>
</body>
</html>"""
    return body


def render_task_page(
    task: Task,
    previous: Task | None,
    following: Task | None,
    tasks: list[Task],
    repo_url: str | None,
) -> str:
    root = "../"
    sections = task.sections
    code_blocks = task.code_blocks

    summary = ""
    if task.doc.summary:
        summary = f'<div class="task-summary">{render_markdown(task.doc.summary)}</div>'

    tags = ""
    if task.tags:
        tags = '<ul class="tag-list">' + "".join(
            f'<li class="tag">{html.escape(tag)}</li>' for tag in task.tags
        ) + "</ul>"

    actions = []
    if code_blocks:
        actions.append(render_copy_all_button())
    actions.append(
        f'<a class="btn" href="{root}files/{quote(task.path.name)}" download="{html.escape(task.path.name, quote=True)}">Скачать оригинал .py</a>'
    )
    github = source_url(task.path.name)
    if github:
        actions.append(
            f'<a class="btn btn-ghost" href="{html.escape(github, quote=True)}" target="_blank" rel="noopener noreferrer">Исходник на GitHub</a>'
        )

    meta = f"{task.line_count} {plural_ru(task.line_count, 'строка', 'строки', 'строк')}"
    if sections:
        meta += (
            f" · {len(sections)} "
            f"{plural_ru(len(sections), 'раздел', 'раздела', 'разделов')}"
        )

    document_parts: list[str] = []
    for block in task.doc.blocks:
        if isinstance(block, SectionBlock):
            document_parts.append(
                f'<h2 class="section-title" id="{block.anchor}">'
                f'{html.escape(block.title)}'
                f'<a class="anchor-link" href="#{block.anchor}" aria-label="Ссылка на раздел">#</a>'
                "</h2>"
            )
        elif isinstance(block, CalloutBlock):
            document_parts.append(render_callout(block))
        elif isinstance(block, CodeBlock):
            document_parts.append(render_code_block(block, task.path.name))

    if not code_blocks:
        document_parts.append(
            '<p class="empty-code">В этом шаблоне пока нет кода.</p>'
        )

    pager_parts = []
    if previous:
        pager_parts.append(
            f'<a class="pager-link pager-prev" href="{previous.slug}.html">'
            '<span class="pager-dir">← Предыдущее</span>'
            f'<span class="pager-title">{html.escape(previous.title)}</span></a>'
        )
    else:
        pager_parts.append('<span class="pager-spacer"></span>')
    if following:
        pager_parts.append(
            f'<a class="pager-link pager-next" href="{following.slug}.html">'
            '<span class="pager-dir">Следующее →</span>'
            f'<span class="pager-title">{html.escape(following.title)}</span></a>'
        )
    else:
        pager_parts.append('<span class="pager-spacer"></span>')

    head = render_head(
        f"{task.title} — шаблон Python",
        plain_text(task.doc.summary)
        or f"Готовый Python-шаблон для задания {task.label} ЕГЭ по информатике.",
        root,
        highlight=bool(code_blocks),
    )
    sidebar = render_sidebar(tasks, task, root, sections, repo_url)

    body = f"""{head}
<body>
  <a class="skip-link" href="#content">К содержимому</a>
  {render_topbar(root)}
  <div class="shell">
    {sidebar}
    <main class="content" id="content">
      <div class="content-inner">
        <article class="task-page">
          <nav class="breadcrumb" aria-label="Навигация">
            <a href="{root}index.html">← Все задания</a>
          </nav>
          <header class="task-header">
            <p class="eyebrow">Шаблон · {html.escape(task.path.name)}</p>
            <h1>{html.escape(task.title)}</h1>
            {summary}
            {tags}
            <div class="task-actions">{''.join(actions)}</div>
            <p class="task-meta">{meta}</p>
          </header>
          <div class="doc">
            {''.join(document_parts)}
          </div>
          <nav class="pager" aria-label="Навигация по заданиям">
            {''.join(pager_parts)}
          </nav>
          {render_footer(repo_url)}
        </article>
      </div>
    </main>
  </div>
  <div class="sidebar-backdrop" data-sidebar-backdrop hidden></div>
  <script src="{root}assets/app.js" defer></script>
</body>
</html>"""
    return body


def build_site() -> int:
    if not STATIC.is_dir():
        print("Ошибка: не найдена папка static/", file=sys.stderr)
        return 1

    tasks = discover_tasks()
    repo = repository_url()

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(STATIC, DIST / "assets")
    (DIST / "tasks").mkdir()
    (DIST / "files").mkdir()
    (DIST / ".nojekyll").write_text("", encoding="utf-8", newline="\n")

    for index, task in enumerate(tasks):
        previous = tasks[index - 1] if index > 0 else None
        following = tasks[index + 1] if index + 1 < len(tasks) else None
        page = render_task_page(task, previous, following, tasks, repo)
        (DIST / "tasks" / f"{task.slug}.html").write_text(
            page, encoding="utf-8", newline="\n"
        )
        shutil.copy2(task.path, DIST / "files" / task.path.name)

    (DIST / "index.html").write_text(
        render_index(tasks, repo), encoding="utf-8", newline="\n"
    )

    print(f"Собрано шаблонов: {len(tasks)}")
    if tasks:
        print("Порядок: " + ", ".join(task.label for task in tasks))
    print(f"Сайт готов: {DIST}")
    return 0


def main() -> int:
    try:
        return build_site()
    except AnnotationError as error:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print(
                f"::error file={error.filename},line={error.line}::{error.message}"
            )
        print(f"Ошибка разметки: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
