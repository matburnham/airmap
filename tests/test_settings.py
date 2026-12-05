"""settings.yaml and its loader: a mistake in the file stops the build, by name."""
import ast
from pathlib import Path

import pytest
import yaml

from airmap import settings as S
from airmap.paths import ROOT


def changed(tmp_path, change):
    tree = yaml.safe_load(S.PATH.read_text())
    change(tree)
    p = tmp_path / "settings.yaml"
    p.write_text(yaml.safe_dump(tree))
    return p


def test_the_file_in_the_repository_loads():
    assert set(S.load()) == set(S.DECLARED)


@pytest.mark.parametrize("change, says", [
    (lambda t: t["ground"]["coast"].update(widht_mm=0.2), "unknown setting 'ground.coast.widht_mm'"),
    (lambda t: t["ground"]["coast"].pop("width_mm"), "missing setting 'ground.coast.width_mm'"),
    (lambda t: t["ground"]["coast"].update(width_mm="thin"), "'ground.coast.width_mm' needs a number"),
    (lambda t: t["ground"]["coast"].update(width_mm=30), "'ground.coast.width_mm' is out of range"),
    (lambda t: t["ground"]["coast"].update(width_mm=True), "'ground.coast.width_mm' needs a number"),
    (lambda t: t["ground"]["colour"].update(sea=[0, 0, 300]), "'ground.colour.sea' needs 3 whole"),
    (lambda t: t["air"]["atz"].update(dots_mm=[1.4]), "'air.atz.dots_mm' needs 2 numbers"),
    (lambda t: t["air"]["vrp"].update(wrap_chars=11.5), "'air.vrp.wrap_chars' needs a whole"),
    (lambda t: t["sheet"].update(margin_mm=3), "'sheet.margin_mm' is out of range"),
])
def test_a_mistake_stops_the_build_and_names_the_setting(tmp_path, change, says):
    with pytest.raises(S.SettingsError, match=says.replace(".", r"\.")):
        S.load(changed(tmp_path, change))


def test_a_name_written_twice_is_refused(tmp_path):
    p = tmp_path / "settings.yaml"
    p.write_text(S.PATH.read_text() + "\nsheet:\n  margin_mm: 8\n")
    with pytest.raises(S.SettingsError, match="'sheet' is written twice"):
        S.load(p)


def read_names():
    """The names written out in calls of get() and group() anywhere in the package."""
    got, grouped = set(), set()
    for f in (ROOT / "airmap").rglob("*.py"):
        if f.name == "settings.py":
            continue
        for n in ast.walk(ast.parse(f.read_text())):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id in ("get", "group") and n.args
                    and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)):
                (got if n.func.id == "get" else grouped).add(n.args[0].value)
    return got, grouped


def test_every_setting_is_read():
    got, grouped = read_names()
    unread = [n for n in S.DECLARED if n not in got and n.rsplit(".", 1)[0] not in grouped]
    assert not unread
    assert not got - set(S.DECLARED)


def test_every_setting_has_a_declared_group():
    for prefix in read_names()[1]:
        assert S.group(prefix)
