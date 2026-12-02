"""Passive container for per-tab UI widgets and delegates."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtWidgets import QLineEdit

from delegates.name_delegate import NameDelegate
from delegates.type_delegate import JsonTypeDelegate
from delegates.value import ValueDelegate
from documents.widgets.breadcrumb_bar import BreadcrumbBar
from documents.widgets.parent_level_bar import ParentLevelBar
from tree.filter_proxy import TreeFilterProxy
from tree.view import JsonTreeView
from ui.json_tab_ui import Ui_JsonTab


@dataclass
class ViewState:
    """Per-tab UI references."""

    ui: Ui_JsonTab | None = None
    view: JsonTreeView | None = None
    search_edit: QLineEdit | None = None
    proxy: TreeFilterProxy | None = None
    name_delegate: NameDelegate | None = None
    type_delegate: JsonTypeDelegate | None = None
    value_delegate: ValueDelegate | None = None
    breadcrumb: BreadcrumbBar | None = None
    parent_bar: ParentLevelBar | None = None


__all__ = ["ViewState"]
