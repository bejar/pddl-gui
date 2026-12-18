"""Structural and semantic validation for PDDL domain and problem files.

The validator is intentionally forgiving: it reports hard ``error`` diagnostics
for things that make a file unparseable or ill-formed and ``warning`` diagnostics
for suspicious but legal PDDL.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..i18n import _, ngettext
from .parser import Atom, Expr, ListExpr, atom_value, head, is_atom, parse

DOMAIN_SECTIONS = {
    ":requirements",
    ":types",
    ":constants",
    ":predicates",
    ":functions",
    ":action",
    ":durative-action",
    ":constraints",
}
PROBLEM_SECTIONS = {
    ":domain",
    ":requirements",
    ":objects",
    ":init",
    ":goal",
    ":metric",
    ":constraints",
    ":length",
}
ACTION_SECTIONS = {
    ":parameters",
    ":precondition",
    ":effect",
    ":duration",
    ":condition",
    ":cost",
}
TYPED_LIST_SECTIONS = {":types", ":constants", ":objects"}
LOGICAL_HEADS = {
    "and",
    "or",
    "not",
    "imply",
    "exists",
    "forall",
    "when",
    "=",
    "<",
    ">",
    "<=",
    ">=",
    "increase",
    "decrease",
    "assign",
    "scale-up",
    "scale-down",
}


@dataclass(frozen=True)
class Diagnostic:
    severity: str  # "error" | "warning" | "info"
    message: str
    start: int
    end: int
    line: int
    column: int

    def __str__(self) -> str:
        return f"{self.line}:{self.column} {self.severity}: {self.message}"


@dataclass
class DomainInfo:
    """What the validator needs to know about a domain to check a problem."""

    name: str
    predicates: dict[str, int] = field(default_factory=dict)
    actions: set[str] = field(default_factory=set)


def line_col(source: str, offset: int) -> tuple[int, int]:
    """Return the 1-based line and column of *offset* in *source*."""
    offset = max(0, min(offset, len(source)))
    line = source.count("\n", 0, offset) + 1
    last_newline = source.rfind("\n", 0, offset)
    return line, offset - last_newline


class _Validator:
    def __init__(self, source: str):
        self.source = source
        self.diagnostics: list[Diagnostic] = []

    # -- helpers ---------------------------------------------------------

    def _add(self, severity: str, message: str, expr_or_start, end: int | None = None) -> None:
        if isinstance(expr_or_start, (Atom, ListExpr)):
            start, stop = expr_or_start.start, expr_or_start.end
        else:
            start = int(expr_or_start)
            stop = end if end is not None else start + 1
        line, column = line_col(self.source, start)
        self.diagnostics.append(Diagnostic(severity, message, start, stop, line, column))

    def error(self, message: str, expr_or_start, end: int | None = None) -> None:
        self._add("error", message, expr_or_start, end)

    def warning(self, message: str, expr_or_start, end: int | None = None) -> None:
        self._add("warning", message, expr_or_start, end)

    # -- entry point -----------------------------------------------------

    def validate(self, domain_info: DomainInfo | None = None) -> list[Diagnostic]:
        result = parse(self.source)
        for issue in result.issues:
            self.error(issue.message, issue.start, issue.end)

        if not result.expressions:
            if not result.issues:
                self.error(_("File is empty"), 0)
            return self._sorted()

        for extra in result.expressions[1:]:
            self.warning(_("Extra top-level expression after the first one"), extra)

        root = result.expressions[0]
        if not isinstance(root, ListExpr):
            self.error(_("Expected a top-level '(define ...)' expression"), root)
        elif head(root) != "define":
            self.error(_("Top-level expression must start with 'define'"), root)
        else:
            self._validate_define(root, domain_info)

        return self._sorted()

    def _sorted(self) -> list[Diagnostic]:
        return sorted(self.diagnostics, key=lambda d: (d.start, d.severity != "error"))

    # -- file structure ---------------------------------------------------

    def _validate_define(self, root: ListExpr, domain_info: DomainInfo | None) -> None:
        if len(root.items) < 2 or not isinstance(root.items[1], ListExpr):
            self.error(
                _("Expected '(domain <name>)' or '(problem <name>)' after 'define'"),
                root,
            )
            return
        header = root.items[1]
        kind = head(header)
        if kind == "domain":
            self._validate_domain(root, header)
        elif kind == "problem":
            self._validate_problem(root, header, domain_info)
        else:
            self.error(
                _("Expected '(domain <name>)' or '(problem <name>)' after 'define'"),
                header,
            )

    def _validate_domain(self, root: ListExpr, header: ListExpr) -> None:
        if len(header.items) < 2 or not is_atom(header.items[1]):
            self.error(_("Domain header must look like '(domain <name>)'"), header)

        seen: set[str] = set()
        for item in root.items[2:]:
            if not isinstance(item, ListExpr):
                self.error(_("Expected a domain section such as '(:requirements ...)'"), item)
                continue
            section = head(item)
            if section is None:
                self.error(_("Empty section"), item)
                continue
            if not section.startswith(":"):
                self.error(
                    _("Expected a section keyword, found '{section}'").format(section=section),
                    item.items[0],
                )
                continue
            if section in seen and section not in {":action", ":durative-action"}:
                self.warning(
                    _("Duplicate section '{section}'").format(section=section), item.items[0]
                )
            seen.add(section)

            if section not in DOMAIN_SECTIONS:
                self.warning(
                    _("Unknown domain section '{section}'").format(section=section), item.items[0]
                )
            elif section == ":predicates":
                self._validate_predicates(item)
            elif section == ":action":
                self._validate_action(item)
            elif section == ":durative-action":
                self._validate_action(item, durative=True)
            elif section == ":requirements":
                self._validate_requirements(item)
            elif section in TYPED_LIST_SECTIONS:
                self._validate_typed_list(item)

    def _validate_problem(
        self, root: ListExpr, header: ListExpr, domain_info: DomainInfo | None
    ) -> None:
        if len(header.items) < 2 or not is_atom(header.items[1]):
            self.error(_("Problem header must look like '(problem <name>)'"), header)

        seen: set[str] = set()
        domain_ref: str | None = None
        for item in root.items[2:]:
            if not isinstance(item, ListExpr):
                self.error(_("Expected a problem section such as '(:init ...)'"), item)
                continue
            section = head(item)
            if section is None:
                self.error(_("Empty section"), item)
                continue
            if not section.startswith(":"):
                self.error(
                    _("Expected a section keyword, found '{section}'").format(section=section),
                    item.items[0],
                )
                continue
            if section in seen:
                self.warning(
                    _("Duplicate section '{section}'").format(section=section), item.items[0]
                )
            seen.add(section)

            if section not in PROBLEM_SECTIONS:
                self.warning(
                    _("Unknown problem section '{section}'").format(section=section), item.items[0]
                )
            elif section == ":domain":
                if len(item.items) != 2 or not is_atom(item.items[1]):
                    self.error(_("':domain' must be followed by a single domain name"), item)
                else:
                    domain_ref = item.items[1].value
            elif section == ":requirements":
                self._validate_requirements(item)
            elif section in TYPED_LIST_SECTIONS:
                self._validate_typed_list(item)
            elif section == ":init":
                self._validate_init(item)
            elif section == ":goal":
                self._validate_goal(item)

        if domain_ref is None:
            self.error(_("Problem is missing '(:domain <name>)'"), header)
        elif domain_info is not None:
            if domain_ref.lower() != domain_info.name.lower():
                self.error(
                    _(
                        "Problem names domain '{problem_domain}' but the open domain is '{domain}'"
                    ).format(problem_domain=domain_ref, domain=domain_info.name),
                    header,
                )
            self._check_problem_against_domain(root, domain_info)

    # -- shared section validators ---------------------------------------

    def _validate_requirements(self, section: ListExpr) -> None:
        for requirement in section.items[1:]:
            if not is_atom(requirement) or not requirement.value.startswith(":"):
                self.error(_("Requirement must look like ':strips'"), requirement)

    def _validate_typed_list(self, section: ListExpr) -> None:
        entries = section.items[1:]
        if not entries:
            self.warning(
                _("'{section}' is empty").format(section=head(section) or ""), section
            )
            return
        expect_type = False
        for entry in entries:
            if not is_atom(entry):
                self.error(_("Expected a name here"), entry)
                continue
            if entry.value == "-":
                if expect_type:
                    self.error(_("Two '-' in a row"), entry)
                expect_type = True
            else:
                if expect_type and entry.value.startswith("?"):
                    self.error(_("Expected a type name after '-'"), entry)
                expect_type = False
        if expect_type:
            self.error(_("Missing type name after '-'"), entries[-1])

    def _validate_predicates(self, section: ListExpr) -> None:
        for predicate in section.items[1:]:
            if not isinstance(predicate, ListExpr):
                self.error(_("Predicate declaration must be a list"), predicate)
                continue
            if not predicate.items or not is_atom(predicate.items[0]):
                self.error(
                    _("Predicate declaration must start with a predicate name"), predicate
                )
                continue
            if predicate.items[0].value.startswith(":"):
                self.error(_("Predicate name must not start with ':'"), predicate.items[0])
            for argument in predicate.items[1:]:
                if not is_atom(argument):
                    self.error(
                        _("Predicate arguments must be variables or type names"), argument
                    )

    def _validate_action(self, section: ListExpr, durative: bool = False) -> None:
        label = ":durative-action" if durative else ":action"
        if len(section.items) < 2 or not is_atom(section.items[1]):
            self.error(_("'{label}' needs an action name").format(label=label), section)
            return
        name = section.items[1].value
        seen: set[str] = set()
        index = 2
        while index < len(section.items):
            item = section.items[index]
            if not is_atom(item) or not item.value.startswith(":"):
                self.error(_("Expected an action keyword like ':parameters'"), item)
                index += 1
                continue
            key = item.value.lower()
            if key in seen:
                self.warning(_("Duplicate action keyword '{key}'").format(key=key), item)
            seen.add(key)
            if key not in ACTION_SECTIONS:
                self.warning(_("Unknown action keyword '{key}'").format(key=key), item)
            if index + 1 >= len(section.items):
                self.error(_("'{key}' is missing its value").format(key=key), item)
                index += 1
                continue
            value = section.items[index + 1]
            if key == ":parameters":
                self._validate_parameters(value)
            elif key in (":precondition", ":effect", ":condition"):
                self._validate_expression(value, key)
            index += 2

        for required in (":parameters", ":precondition", ":effect"):
            if required not in seen:
                self.warning(
                    _("Action '{name}' is missing '{required}'").format(
                        name=name, required=required
                    ),
                    section.items[1],
                )

    def _validate_parameters(self, value: Expr) -> None:
        if not isinstance(value, ListExpr):
            self.error(_("':parameters' must be a parenthesized list"), value)
            return
        if not value.items:
            return
        expect_type = False
        last: Expr | None = None
        for entry in value.items:
            if isinstance(entry, ListExpr):
                # Nested groups such as ((?x - type) (?y - type)) are also accepted.
                self._validate_parameters(entry)
                expect_type = False
                continue
            if not is_atom(entry):
                self.error(_("Parameters must be variables or type names"), entry)
                continue
            last = entry
            if entry.value == "-":
                if expect_type:
                    self.error(_("Two '-' in a row"), entry)
                expect_type = True
            elif entry.value.startswith("?"):
                if expect_type:
                    self.error(_("Expected a type name after '-'"), entry)
                expect_type = False
            else:
                if not expect_type:
                    self.warning(
                        _("Unexpected parameter token '{token}'").format(token=entry.value),
                        entry,
                    )
                expect_type = False
        if expect_type and last is not None:
            self.error(_("Missing type name after '-'"), last)

    def _validate_expression(self, expr: Expr, context: str) -> None:
        if not isinstance(expr, ListExpr):
            self.error(
                _("'{context}' must be a parenthesized expression").format(context=context), expr
            )
            return
        items = expr.items
        if not items:
            self.error(_("Empty expression '()'"), expr)
            return
        head_expr = items[0]
        if not is_atom(head_expr):
            self.error(_("Expression must start with a predicate or connective"), head_expr)
            return
        name = head_expr.value.lower()
        if name.startswith(":"):
            self.error(
                _("Unexpected section keyword '{keyword}' inside an expression").format(
                    keyword=head_expr.value
                ),
                head_expr,
            )
            return

        if name in {"and", "or"}:
            for child in items[1:]:
                self._validate_expression(child, context)
        elif name == "not":
            self._expect_children(expr, 1)
            for child in items[1:]:
                self._validate_expression(child, context)
        elif name in {"imply", "when"}:
            self._expect_children(expr, 2)
            for child in items[1:]:
                self._validate_expression(child, context)
        elif name in {"forall", "exists"}:
            if len(items) < 2 or not isinstance(items[1], ListExpr):
                self.error(
                    _("'{name}' needs a typed variable list").format(name=name), expr
                )
                return
            self._validate_parameters(items[1])
            for child in items[2:]:
                self._validate_expression(child, context)
        elif name in {
            "=",
            "<",
            ">",
            "<=",
            ">=",
            "increase",
            "decrease",
            "assign",
            "scale-up",
            "scale-down",
        }:
            for child in items[1:]:
                if isinstance(child, ListExpr):
                    self._validate_expression(child, context)
        else:
            for argument in items[1:]:
                if not is_atom(argument):
                    self.error(
                        _(
                            "Argument of predicate '{predicate}' must be an object or variable, "
                            "not a nested expression"
                        ).format(predicate=head_expr.value),
                        argument,
                    )
                elif argument.value.startswith(":"):
                    self.error(
                        _("Unexpected section keyword '{keyword}'").format(
                            keyword=argument.value
                        ),
                        argument,
                    )

    def _expect_children(self, expr: ListExpr, count: int) -> None:
        actual = len(expr.items) - 1
        if actual != count:
            message = ngettext(
                "'{name}' expects {count} argument, found {actual}",
                "'{name}' expects {count} arguments, found {actual}",
                count,
            ).format(name=head(expr), count=count, actual=actual)
            self.error(message, expr)

    def _validate_init(self, section: ListExpr) -> None:
        for fact in section.items[1:]:
            if not isinstance(fact, ListExpr):
                self.error(_("Initial state entries must be parenthesized facts"), fact)
                continue
            if head(fact) is None:
                self.error(_("Empty initial state entry"), fact)
                continue
            if head(fact) == "=":
                continue  # numeric fluent assignment such as (= (total-cost) 0)
            self._validate_expression(fact, ":init")

    def _validate_goal(self, section: ListExpr) -> None:
        if len(section.items) < 2:
            self.error(_("':goal' is missing its goal description"), section)
            return
        if len(section.items) > 2:
            self.warning(
                _("':goal' should contain a single goal description"), section.items[2]
            )
        self._validate_expression(section.items[1], ":goal")

    # -- domain / problem cross-checks ------------------------------------

    def _check_problem_against_domain(self, root: ListExpr, domain_info: DomainInfo) -> None:
        for item in root.items[2:]:
            if not isinstance(item, ListExpr):
                continue
            if head(item) not in (":init", ":goal"):
                continue
            for child in item.items[1:]:
                for application in _iter_predicate_applications(child):
                    name = head(application)
                    if name is None:
                        continue
                    expected = domain_info.predicates.get(name)
                    actual = len(application.items) - 1
                    if expected is None:
                        self.warning(
                            _("Predicate '{name}' is not declared in the domain").format(
                                name=name
                            ),
                            application.items[0],
                        )
                    elif expected != actual:
                        message = ngettext(
                            "Predicate '{name}' expects {expected} argument, found {actual}",
                            "Predicate '{name}' expects {expected} arguments, found {actual}",
                            expected,
                        ).format(name=name, expected=expected, actual=actual)
                        self.warning(message, application)


def _iter_predicate_applications(expr: Expr):
    """Yield predicate applications inside a goal/init expression, skipping connectives."""
    if not isinstance(expr, ListExpr) or not expr.items:
        return
    name = head(expr)
    if name is None:
        return
    if name in {"and", "or", "not", "imply", "when"}:
        for child in expr.items[1:]:
            yield from _iter_predicate_applications(child)
    elif name in {"forall", "exists"}:
        if len(expr.items) >= 3:
            yield from _iter_predicate_applications(expr.items[2])
    elif name not in LOGICAL_HEADS:
        yield expr


def validate_source(source: str, domain_info: DomainInfo | None = None) -> list[Diagnostic]:
    """Validate a domain or problem file. Pass *domain_info* to cross-check a problem."""
    return _Validator(source).validate(domain_info)


def classify(source: str) -> str | None:
    """Return 'domain', 'problem', or None for *source*."""
    result = parse(source)
    if not result.expressions:
        return None
    root = result.expressions[0]
    if not isinstance(root, ListExpr) or head(root) != "define" or len(root.items) < 2:
        return None
    header = root.items[1]
    if not isinstance(header, ListExpr):
        return None
    kind = head(header)
    return kind if kind in ("domain", "problem") else None


def extract_domain_info(source: str) -> DomainInfo | None:
    """Collect the domain name, predicate arities and action names from a domain file."""
    result = parse(source)
    if not result.expressions:
        return None
    root = result.expressions[0]
    if not isinstance(root, ListExpr) or head(root) != "define" or len(root.items) < 2:
        return None
    header = root.items[1]
    if not isinstance(header, ListExpr) or head(header) != "domain":
        return None
    name = atom_value(header.items[1]) if len(header.items) > 1 else None
    info = DomainInfo(name=name or "domain")

    for item in root.items[2:]:
        if not isinstance(item, ListExpr):
            continue
        section = head(item)
        if section == ":predicates":
            for predicate in item.items[1:]:
                if not isinstance(predicate, ListExpr) or not predicate.items:
                    continue
                predicate_name = atom_value(predicate.items[0])
                if predicate_name is None:
                    continue
                arity = sum(
                    1
                    for argument in predicate.items[1:]
                    if isinstance(argument, Atom) and argument.value.startswith("?")
                )
                info.predicates[predicate_name.lower()] = arity
        elif section == ":action" and len(item.items) > 1:
            action_name = atom_value(item.items[1])
            if action_name:
                info.actions.add(action_name.lower())

    return info
