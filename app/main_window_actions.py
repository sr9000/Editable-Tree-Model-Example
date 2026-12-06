from tree_actions.clipboard import clipboard_text_is_valid_data
from tree_actions.field_case import FIELD_CASE_ORDER


def setup_connections(window):
    window.appExitAction.triggered.connect(window.close)

    window.fileCreateNewAction.triggered.connect(window.create_new_file)
    window.fileNewFromClipboardAction.triggered.connect(window.new_from_clipboard)
    window.fileOpenAction.triggered.connect(window.open_file_dialog)
    window.fileSaveAction.triggered.connect(window.save_file)
    window.fileSaveAsAction.triggered.connect(window.save_file_as)
    window.fileReloadAction.triggered.connect(window.reload_from_disk)
    window.fileCopyPathAction.triggered.connect(window.copy_current_file_path)
    window.fileCloseTabAction.triggered.connect(window.close_current_tab)
    window.fileReopenTabAction.triggered.connect(window.reopen_closed_tab)

    window.fileMenu.aboutToShow.connect(window.update_actions)
    window.actionsMenu.aboutToShow.connect(window.update_actions)
    window.navigationMenu.aboutToShow.connect(window.update_actions)
    window.viewMenu.aboutToShow.connect(window.update_actions)
    window.viewMenu.aboutToShow.connect(window._view_settings.refresh_display_options_menu_entries)
    window.rowInsertAction.triggered.connect(window.insert_row_smart)
    window.rowInsertBeforeAction.triggered.connect(window.insert_row_before)
    window.rowInsertAfterAction.triggered.connect(window.insert_row_after)
    window.rowRemoveAction.triggered.connect(window.remove_row)
    window.rowMoveUpAction.triggered.connect(window.move_row_up)
    window.rowMoveDownAction.triggered.connect(window.move_row_down)
    window.rowMoveOutUpAction.triggered.connect(window.move_row_out_up)
    window.rowMoveOutDownAction.triggered.connect(window.move_row_out_down)

    window.navigationGoToSiblingAction.triggered.connect(window.navigate_to_sibling)
    window.navigationGoToParentAction.triggered.connect(window.navigate_to_parent)
    window.navigationPreviousSiblingAction.triggered.connect(window.navigate_previous_sibling)
    window.navigationNextSiblingAction.triggered.connect(window.navigate_next_sibling)
    window.navigationFirstSiblingAction.triggered.connect(window.navigate_first_sibling)
    window.navigationLastSiblingAction.triggered.connect(window.navigate_last_sibling)
    window.navigationGoToChildAction.triggered.connect(window.navigate_to_child)
    window.navigationGoToSelectorAction.triggered.connect(window.navigate_to_selector)
    window.navigationUpTenRowsAction.triggered.connect(window.navigate_up_ten_rows)
    window.navigationDownTenRowsAction.triggered.connect(window.navigate_down_ten_rows)
    window.navigationBackAction.triggered.connect(window.navigate_back)
    window.navigationForwardAction.triggered.connect(window.navigate_forward)

    window.viewExpandAllAction.triggered.connect(window.expand_all)
    window.viewCollapseAllAction.triggered.connect(window.collapse_all)
    window.viewZoomInAction.triggered.connect(window.zoom_in)
    window.viewZoomOutAction.triggered.connect(window.zoom_out)
    window.viewResetZoomAction.triggered.connect(window.reset_zoom)
    window.viewSelectRegularFontAction.triggered.connect(window.select_regular_font)
    window.viewSelectMonospaceFontAction.triggered.connect(window.select_monospace_font)
    window.viewMonospaceFieldsAction.toggled.connect(window.toggle_monospace_fields)
    window.viewValidationPanelAction.toggled.connect(window.validation_dock.setVisible)
    window.validation_dock.visibilityChanged.connect(window.viewValidationPanelAction.setChecked)

    window._setup_theme_menu()

    for case_style in FIELD_CASE_ORDER:
        action = window._switch_case_actions[case_style]
        action.triggered.connect(lambda _checked=False, s=case_style: window.switch_document_case(s))

    window.update_actions()

    window.tabWidget.tabCloseRequested.connect(window.close_tab)
    window.tabWidget.currentChanged.connect(window._on_tab_changed)


def update_actions(window):
    tab = window._current_tab()
    has_tab = tab is not None
    can_edit = bool(tab and not tab.editability.is_read_only)
    has_valid_index = bool(tab and tab.view_controller.has_current())
    nav = tab.navigation if tab is not None else None
    filter_active = bool(nav is not None and nav.filter_active)
    structural_navigation = bool(has_valid_index and not filter_active)

    window.fileNewFromClipboardAction.setEnabled(clipboard_text_is_valid_data())
    window.fileSaveAction.setEnabled(has_tab and can_edit and tab.io.dirty)
    window.fileSaveAsAction.setEnabled(has_tab and can_edit)
    window.fileReloadAction.setEnabled(has_tab and can_edit and bool(tab.io.file_path))
    window.fileCopyPathAction.setEnabled(bool(tab and tab.io.file_path))
    window.fileCloseTabAction.setEnabled(has_tab)
    window.fileReopenTabAction.setEnabled(bool(window._tab_lifecycle.closed_tabs_stack))
    window.rowInsertAction.setEnabled(has_valid_index and can_edit)
    window.rowInsertBeforeAction.setEnabled(has_valid_index and can_edit)
    window.rowInsertAfterAction.setEnabled(has_valid_index and can_edit)
    window.rowRemoveAction.setEnabled(has_valid_index and can_edit)
    window.rowMoveUpAction.setEnabled(has_valid_index and can_edit)
    window.rowMoveDownAction.setEnabled(has_valid_index and can_edit)
    window.rowMoveOutUpAction.setEnabled(has_valid_index and can_edit)
    window.rowMoveOutDownAction.setEnabled(has_valid_index and can_edit)

    window.navigationGoToParentAction.setEnabled(structural_navigation)
    window.navigationPreviousSiblingAction.setEnabled(structural_navigation)
    window.navigationNextSiblingAction.setEnabled(structural_navigation)
    window.navigationFirstSiblingAction.setEnabled(structural_navigation)
    window.navigationLastSiblingAction.setEnabled(structural_navigation)
    window.navigationGoToChildAction.setEnabled(structural_navigation)
    window.navigationGoToSiblingAction.setEnabled(structural_navigation)
    window.navigationGoToSelectorAction.setEnabled(has_tab)
    window.navigationUpTenRowsAction.setEnabled(has_valid_index)
    window.navigationDownTenRowsAction.setEnabled(has_valid_index)
    window.navigationBackAction.setEnabled(bool(structural_navigation and nav is not None and nav.history.can_back))
    window.navigationForwardAction.setEnabled(
        bool(structural_navigation and nav is not None and nav.history.can_forward)
    )

    window.viewExpandAllAction.setEnabled(has_tab)
    window.viewCollapseAllAction.setEnabled(has_tab)
    window.viewZoomInAction.setEnabled(has_tab)
    window.viewZoomOutAction.setEnabled(has_tab)
    window.viewResetZoomAction.setEnabled(has_tab)
    window.switchCaseMenu.setEnabled(has_tab and can_edit)
