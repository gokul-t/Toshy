"""Regression tests for terminal and JetBrains desktop shortcuts."""

import ast
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.shipped_paths import SHIPPED_DIR

CONFIG_PATH = Path(SHIPPED_DIR) / "default-toshy-config" / "toshy_config.py"


def _keymap(name):
    tree = ast.parse(CONFIG_PATH.read_text(encoding="utf-8"))
    matches = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "keymap"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == name
    ]
    assert len(matches) == 1
    return matches[0]


def _bindings(keymap):
    expression = ast.Expression(keymap.args[1])
    return eval(
        compile(expression, str(CONFIG_PATH), "eval"), {"C": str, "bind": "bind"}
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("LC-Enter", "Super-Enter"),
        ("LC-RC-Enter", "LC-Super-Enter"),
        ("Alt-LC-Enter", "Alt-Super-Enter"),
        ("Shift-Alt-LC-Enter", "Shift-Alt-Super-Enter"),
        ("Alt-LC-Tab", ["bind", "Super-Alt-Tab"]),
        ("Shift-Alt-LC-Tab", ["bind", "Super-Shift-Alt-Tab"]),
    ],
)
def test_global_shortcuts(source, expected):
    assert _bindings(_keymap("Terminal support global shortcuts"))[source] == expected


@pytest.mark.parametrize(
    ("focused", "terminal", "jetbrains", "remote", "expected"),
    [
        (True, True, False, False, True),
        (True, False, True, False, True),
        (True, True, True, False, True),
        (False, True, False, False, False),
        (False, False, True, False, False),
        (True, False, False, False, False),
        (True, True, False, True, False),
        (True, False, True, True, False),
    ],
)
def test_tiling_shortcuts_are_local_focused_terminals_and_jetbrains(
    focused, terminal, jetbrains, remote, expected
):
    keymap = _keymap("Terminal support global shortcuts")
    when = next(keyword.value for keyword in keymap.keywords if keyword.arg == "when")
    env = {
        "cnfg": SimpleNamespace(screen_has_focus=focused),
        "ctx_app_is_terminal": terminal,
        "ctx_app_is_remote": remote,
        "hmp_my_ctrl_apps": lambda ctx: jetbrains,
    }
    predicate = eval(compile(ast.Expression(when), str(CONFIG_PATH), "eval"), env)
    assert predicate(SimpleNamespace()) is expected


def test_existing_shortcuts_are_not_preempted():
    shared = _bindings(_keymap("Terminal support global shortcuts"))
    for shortcut in (
        "LC-RC-F",
        "LC-RC-Q",
        "LC-RC-Up",
        "LC-RC-Down",
        "Shift-LC-RC-Up",
        "Shift-LC-RC-Down",
        "Shift-LC-RC-Enter",
        "Shift-Alt-LC-Left",
        "Shift-Alt-LC-Right",
    ):
        assert shortcut not in shared


def test_shortcuts_are_unique():
    keymap = _keymap("Terminal support global shortcuts")
    shortcuts = [key.args[0].value for key in keymap.args[1].keys]
    assert len(shortcuts) == len(set(shortcuts))
