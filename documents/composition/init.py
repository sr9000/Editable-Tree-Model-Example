"""Bootstrap helpers for :class:`documents.tab.JsonTab`."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QTimer

import settings
from documents.composition.demo_data import build_demo_data
from documents.composition.dependencies import JsonTabServices, build_legacy_json_tab_services
from documents.composition.setup import (
    init_delegates_and_connections,
    init_layout,
    init_model,
    init_search_filter,
    init_shortcuts,
    init_validation_state,
)
from documents.controllers.appearance import JsonTabAppearanceController
from documents.controllers.editability import JsonTabEditabilityController
from documents.controllers.history import TabHistoryController
from documents.controllers.navigation import JsonTabNavigationController
from documents.controllers.validation import TabValidationController
from documents.controllers.view import ViewController
from documents.seams.mutation_gateway import DocumentMutationGateway
from documents.states.editing_controller import EditingController
from documents.states.io_controller import IoController
from documents.states.view_state import ViewState
from state.affix_mru import AffixMRU
from themes.icon_provider import IconProvider
from themes.spec import ThemeSpec
from tree.model import JsonTreeModel

_DEFAULT_DATA = object()


def _bootstrap_affix_mru(tab: "JsonTab") -> None:
    node_count = tab.model.estimated_item_count
    if isinstance(node_count, int) and node_count > settings.LOADING_AUTO_EXPAND_MAX_NODES:
        QTimer.singleShot(0, lambda: tab._editing.affix_mru.bootstrap_from_tree(tab.model.root_item))
        return
    tab._editing.affix_mru.bootstrap_from_tree(tab.model.root_item)


def bootstrap(
    tab: "JsonTab",
    *,
    update_actions_callback: Callable[[], None] | None,
    status_message_callback: Callable[[str, int], None] | None,
    permanent_message_callback: Callable[[str], None] | None,
    data: Any,
    file_path: str | None,
    show_root: bool,
    theme: ThemeSpec | None,
    icon_provider: IconProvider | None,
    save_format: str | None,
    services: JsonTabServices | None,
    prebuilt_model: JsonTreeModel | None = None,
    defer_validation_init: bool = False,
) -> None:
    """Populate *tab* with controllers, model, view, delegates and validation."""

    tab._view_state = ViewState()
    tab._editing = EditingController(tab)
    tab._appearance = JsonTabAppearanceController(tab)
    tab._navigation = JsonTabNavigationController(tab, tab.edit_name_or_value_from_enter)
    tab._editability = JsonTabEditabilityController(tab)

    resolved_services = services or build_legacy_json_tab_services(
        update_actions_callback=update_actions_callback,
        status_message_callback=status_message_callback,
        permanent_message_callback=permanent_message_callback,
        theme=theme,
        icon_provider=icon_provider,
    )
    if services is not None and (theme is not None or icon_provider is not None):
        resolved_services = JsonTabServices(
            host=services.host,
            theme=theme if theme is not None else services.theme,
            icon_provider=icon_provider if icon_provider is not None else services.icon_provider,
        )

    tab._host = resolved_services.host
    tab._appearance.initialize(resolved_services.theme, resolved_services.icon_provider)

    init_layout(tab)
    tab._editability.capture_editable_view_state()
    tab.appearance.sync_icon_size_with_font()

    if data is _DEFAULT_DATA:
        model_data = build_demo_data()
    else:
        model_data = data if data is not None else {}

    tab._editing.affix_mru = AffixMRU()

    tab._io = IoController(tab, file_path=file_path, save_format=save_format)
    tab._io.dirtyChanged.connect(tab.dirtyChanged.emit)

    init_model(tab, model_data, show_root=show_root, prebuilt_model=prebuilt_model)

    tab._editing.history = TabHistoryController(tab)
    _bootstrap_affix_mru(tab)
    tab._editing.mutations = DocumentMutationGateway(tab)

    tab._validation = TabValidationController(
        tab,
        tab.model,
        on_schema_changed=lambda ref: tab.schemaChanged.emit(ref),
        on_validation_changed=lambda idx: tab.validationChanged.emit(idx),
        initial_data=model_data,
    )

    init_delegates_and_connections(tab)
    tab.appearance.set_monospace_fields_enabled(tab.appearance.monospace_fields_enabled)
    init_shortcuts(tab)
    init_search_filter(tab)
    tab._navigation.attach()

    # Create the viewport controller after the view and proxy exist.
    view_controller = ViewController(tab)
    tab._view_controller = view_controller
    view_controller.viewportRequested.connect(view_controller.apply_request)
    # Install the severity provider before the first revalidation.
    tab.model.set_issue_index_provider(tab.validation.severity_provider)
    tab.validationChanged.connect(tab.validation.on_validation_changed)
    if not defer_validation_init:
        init_validation_state(tab, model_data)

    tab.undo_stack.cleanChanged.connect(tab.io.on_clean_changed)
    tab.undo_stack.indexChanged.connect(tab.editing.move.on_undo_index_changed)
    tab.undo_stack.setClean()
    tab.io.set_dirty(False)
