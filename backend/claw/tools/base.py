"""Tool definitions.

The model never runs code. It can only name a registered tool and supply
arguments; the arguments are validated against the tool's Pydantic model
before anything happens, and the tool's risk level decides whether it runs,
asks the user, or is refused.
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict, ValidationError

from claw.agent.schemas import Capability
from claw.config import Settings, describe_validation_error
from claw.permissions.policy import canonical_path
from claw.permissions.policy import PermissionPolicy, RiskLevel

if TYPE_CHECKING:
    from claw.browser.session import BrowserSession
    from claw.computer.driver import DesktopSession


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class NoArgs(ToolArgs):
    pass


@dataclass
class ToolResult:
    ok: bool
    summary: str  # one line, shown to the user and the model
    data: dict[str, Any] = field(default_factory=dict)
    verified: bool = False  # True only when the tool checked that the effect really happened
    untrusted_text: str = ""  # page/document content: fed to the model as data, never as instructions



def as_str_list(value, limit: int | None = None, extra_separators: str = "") -> object:
    """A list of strings, from whatever shape a brain sent.

    Small brains write a string where a list was asked for - `to: "a@b.com,
    c@d.com"`, `keys: "ctrl+s"`, `columns: "Name, Price"` - and pydantic
    refuses the whole call. Nothing about those requests is unclear, and the
    answer is not more prompting: a tool that only accepts one spelling of an
    unambiguous argument is brittle, and it is brittle on every brain.

    Returns the value untouched when it is not a string, so a correct call
    costs nothing and a shape this cannot read still reaches pydantic and gets
    pydantic's own error.
    """
    if not isinstance(value, str):
        if isinstance(value, list):
            cleaned = [str(v).strip() for v in value if str(v).strip()]
            return cleaned[:limit] if limit else cleaned
        return value
    text = value
    for sep in ";\n" + extra_separators:
        text = text.replace(sep, ",")
    parts = [p.strip() for p in text.split(",") if p.strip()]
    return parts[:limit] if limit else parts


def as_int_list(value, limit: int | None = None) -> object:
    """The same, for a box or a size written as "0, 0, 100, 100"."""
    if isinstance(value, str):
        parts = [p.strip() for p in value.replace(";", ",").split(",") if p.strip()]
        try:
            nums = [int(float(p)) for p in parts]
        except ValueError:
            return value          # let pydantic explain it
        return nums[:limit] if limit else nums
    return value

class ToolError(Exception):
    """An expected failure with a message fit for the user and the model."""

    def __init__(self, message: str, *, transient: bool = False):
        super().__init__(message)
        self.message = message
        self.transient = transient


@dataclass
class TaskMemory:
    """What Claw has actually seen and made during one task (used to stop invented facts)."""

    seen_text: list[str] = field(default_factory=list)
    seen_files: set[str] = field(default_factory=set)
    outputs: list[dict[str, Any]] = field(default_factory=list)
    read_untrusted: bool = False  # anything from the web, a file or an app has been read
    injection_seen: bool = False  # that content tried to give Claw instructions
    app_state: dict[str, Any] = field(default_factory=dict)  # per-app working state a tool sets up and a later tool completes

    def corpus(self) -> str:
        return "\n".join(self.seen_text)

    def note_file(self, path: str | Path) -> None:
        """Record that Claw really opened this file."""
        self.seen_files.add(str(canonical_path(path)))

    def saw_file(self, location: str) -> bool:
        """Was this file opened in this task, however the path is spelled?"""
        if location in self.seen_files:
            return True
        try:
            return str(canonical_path(location)) in self.seen_files
        except (OSError, ValueError):  # not a usable path (e.g. a URL, or too long)
            return False


@dataclass
class ToolContext:
    settings: Settings
    policy: PermissionPolicy
    data_dir: Path
    browser: "BrowserSession"
    task_id: str
    desktop: "DesktopSession | None" = None
    # Reads an image with a model that can see (online Google AI, or the offline seeing model).
    vision: Callable[[bytes, str], Awaitable[str]] | None = None
    start_menu_dirs: list[Path] | None = None  # tests only; None = the real Start menu
    memory: TaskMemory = field(default_factory=TaskMemory)
    llm: Any = None  # the brain adapter, for tools that summarise long documents in chunks
    docs: Any = None  # PdfPipeline (OCR-aware PDF reading with a cache)
    # Stop and ask the person for something only they can do - a password, a code
    # sent to their phone, a CAPTCHA. Returns True to carry on, False to stop, and
    # None when nobody answered in time. None outside a running task.
    ask_user: Callable[[dict[str, Any]], Awaitable[bool | None]] | None = None
    #: Recent tasks, for the daily briefing. A callable rather than the database
    #: itself: a tool can read what happened, never change it.
    recent_tasks: Callable[[int], list[dict[str, Any]]] | None = None
    #: What S-CLAW remembers about the person. None when memory is unavailable.
    memory_store: Any = None


Handler = Callable[[ToolArgs, ToolContext], Awaitable[ToolResult]]
Precheck = Callable[[ToolArgs, ToolContext], None]
RiskFn = Callable[[ToolArgs, ToolContext], RiskLevel]
#: One sentence for the approval card: what approving this would actually do,
#: in terms of what is on screen rather than in terms of the arguments.
ContextFn = Callable[[ToolArgs, ToolContext], str]

# Words that turn a click into a consequential action that always needs the user's OK.
CONSEQUENTIAL = re.compile(
    r"\b(send|delete|remove|erase|discard|buy|purchase|pay|checkout|place order|order now|transfer|"
    r"submit|post|publish|uninstall|format|empty|sign out|log out|unsubscribe|confirm)\b",
    re.I,
)


def escalate_by_label(label: str, base: RiskLevel) -> RiskLevel:
    return RiskLevel.DESTRUCTIVE if CONSEQUENTIAL.search(label or "") else base


@dataclass
class ToolSpec:
    name: str
    description: str
    capability: Capability
    risk: RiskLevel
    args_model: type[ToolArgs]
    handler: Handler
    # A sensitive scope overrides the risk decision with its own setting (e.g. browser history).
    sensitive_scope: str | None = None
    # Cheap checks run BEFORE asking the user, so nobody approves a step that cannot work.
    precheck: Precheck | None = None
    # Some actions are riskier than their tool's default (e.g. clicking a button labelled "Send").
    risk_for: RiskFn | None = None
    # Some arguments do not say what they do. ["enter"] is one of them.
    context_for: ContextFn | None = None

    def effective_risk(self, args: ToolArgs, ctx: ToolContext) -> RiskLevel:
        return self.risk_for(args, ctx) if self.risk_for else self.risk

    def approval_context(self, args: ToolArgs, ctx: ToolContext) -> str:
        """What approving this would do, for the person deciding.

        Never raises: a missing sentence costs some clarity, an exception here
        would cost the approval itself.
        """
        if self.context_for is None:
            return ""
        try:
            return self.context_for(args, ctx) or ""
        except Exception:   # noqa: BLE001 - an explanation is never worth a crash
            return ""

    def parse_args(self, raw: Any) -> ToolArgs:
        if raw is None:
            raw = {}
        if not isinstance(raw, dict):
            raise ToolError(f"Arguments for {self.name} must be an object.")
        raw = _with_synonyms(raw, set(self.args_model.model_fields))
        # An unknown argument left EMPTY ("image": "") says nothing, so it is dropped rather than
        # failing the step: speed trial, 25 Dec - one empty "image" cost the Light brain three turns.
        # An unknown argument WITH a value is still refused: it usually means a misunderstanding.
        raw = {k: v for k, v in raw.items() if k in self.args_model.model_fields or v not in ("", None, [], {})}
        # A small brain writes "None" or "null" for "not this one" (benchmark, 2 Nov: group_by="None").
        for k, f in self.args_model.model_fields.items():
            if isinstance(raw.get(k), str) and raw[k].strip().lower() in ("none", "null", "n/a") and not f.is_required() and f.default is None:
                raw[k] = None
            # 0 or false for an optional filter means "not this filter" (run 3: not_modified_in_days=0).
            if raw.get(k) in (0, "0", False) and not f.is_required() and f.default is None and \
                    any(getattr(m, "ge", None) == 1 or getattr(m, "gt", None) == 0 for m in f.metadata):
                raw[k] = None
        try:
            return self.args_model.model_validate(raw)
        except ValidationError as exc:
            raise ToolError(f"Invalid arguments for {self.name}: " + "; ".join(describe_validation_error(exc))) from exc

    def for_model(self) -> dict[str, Any]:
        schema = self.args_model.model_json_schema()
        schema.pop("title", None)
        return {"name": self.name, "description": self.description, "risk": self.risk.value, "args": schema}


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"tool {spec.name} registered twice")
        self._tools[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def all(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def names(self) -> list[str]:
        return list(self._tools)


# Names a brain uses for an argument, and what the tool calls it. The 2B brain on Windows
# sent list_folder {"path": "Documents"} and was refused for an "extra input", then gave up.
_SYNONYMS = {
    "folder": ("path", "directory", "dir", "folder_path", "location"),
    "path": ("file", "file_path", "filepath", "filename", "file_name", "document", "pdf"),
    "file_name": ("filename", "name", "file", "output_name"),
    "source_folder": ("source", "from", "from_folder", "folder", "src"),
    "destination_folder": ("destination", "to", "to_folder", "target", "dest", "target_folder"),
    "pattern": ("file", "filename", "files", "name"),
    "query": ("q", "search", "text", "term"),
    "text": ("content", "contents", "body", "message"),
    "expected_text": ("expected", "text", "content", "contents"),
    "title": ("headline", "name", "heading"),
    # type_into / click_control take the box's name; the brain says "control" or "field"
    # (real Windows trial 16: seven rejected steps for {"control": "address bar"}).
    "name": ("control", "field", "box", "label", "control_name", "app", "application", "program", "app_name"),
    "url": ("link", "address", "href"),
}


def _with_synonyms(raw: dict, fields: set[str]) -> dict:
    """Rename arguments given under a common other name to the name the tool uses."""
    out = dict(raw)
    for field, names in _SYNONYMS.items():
        if field not in fields or field in out:
            continue
        for n in names:
            if n in out and n not in fields:
                out[field] = out.pop(n)
                break
    return out
