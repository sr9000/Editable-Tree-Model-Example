from __future__ import annotations

import binascii
import zlib

from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QComboBox, QLineEdit, QStyleOptionViewItem, QWidget

from core.datetime_parsing.enums import DateTimeCategory
from core.raw_numeric import REASON_UNKNOWN, RawNumericValue
from core.safe_mpq import safe_mpq_from_any
from delegates.number_affix_delegate import (
    is_affix_json_type,
    is_integer_json_type,
    kind_for_json_type,
    normalize_affix_value,
    validate_affix_value,
)
from editors.context import EditorContextProtocol, ValueDelegateProtocol
from editors.inline.affix_composite import AffixCompositeEditor
from editors.inline.bigint_spinbox import QBigIntSpinBox
from editors.inline.caps_safe_line import _CapsLockSafeLineEdit
from editors.inline.datetime.better_dt_editor import BetterDateTimeEditor
from editors.inline.mpq_spinbox import QMpqSpinBox
from editors.inline.raw_numeric_line import RawNumericLineEdit
from editors.inline.secret_line import _SecretEditorWatcher, _SecretLineEdit
from editors.windowed.color_dialog import create_color_picker
from editors.windowed.hex_dialog import QHexDialog
from editors.windowed.multiline_dialog import QMultilineDialog
from state.edit_limits import get_multiline_edit_warning_limit_chars, get_string_edit_warning_limit_chars
from tree.codecs.bytes_codec import decode_bytes, detect_binary_facets, encode_bytes
from tree.codecs.color_codec import color_to_html, parse_color
from tree.item import JsonTreeItem
from tree.types import TEXT_LINE_FAMILY, TEXT_MULTI_FAMILY, JsonType

__all__ = ["EditorContextProtocol", "ValueDelegateProtocol", "_SecretEditorWatcher", "_SecretLineEdit"]


def _to_index(index: QModelIndex | QPersistentModelIndex) -> QModelIndex:
    if isinstance(index, QPersistentModelIndex):
        return QModelIndex(index)
    return index


def _source_index(index: QModelIndex | QPersistentModelIndex) -> QModelIndex:
    idx = _to_index(index)
    model = idx.model()
    if isinstance(model, QSortFilterProxyModel):
        return model.mapToSource(idx)
    return idx


def _commit(
    delegate: ValueDelegateProtocol,
    index: QModelIndex | QPersistentModelIndex,
    value,
    role: Qt.ItemDataRole = Qt.ItemDataRole.EditRole,
    host=None,
) -> bool:
    idx = _to_index(index)
    if idx.model() is None:
        return False
    ctx = delegate._context_for(host)
    result = ctx.commit(idx, value, role)
    return bool(result)


def _notify_status(delegate: ValueDelegateProtocol, host, message: str, timeout: int = 3000) -> None:
    delegate._context_for(host).notify_status(message, timeout)


def _confirm_large_binary_edit(delegate: ValueDelegateProtocol, host, payload_size: int) -> bool:
    return delegate._context_for(host).confirm_large_binary_edit(host, payload_size)


def _confirm_large_text_edit(
    delegate: ValueDelegateProtocol, host, *, text_len: int, limit: int, title: str, kind: str
) -> bool:
    return delegate._context_for(host).confirm_large_text_edit(
        host, text_len=text_len, limit=limit, title=title, kind=kind
    )


def create_value_editor(
    delegate: ValueDelegateProtocol, parent: QWidget, option: QStyleOptionViewItem, index: QModelIndex
) -> QWidget | None:
    src_idx = _source_index(index)
    item: JsonTreeItem = src_idx.internalPointer()

    editor = None
    match item.json_type:
        case _ if is_affix_json_type(item.json_type):
            ctx = delegate._context_for(parent)
            mru = ctx.affix_mru()
            kind = kind_for_json_type(item.json_type)
            mru_items = mru.items(kind) if mru is not None else []
            icon = QIcon()
            provider = ctx.icon_provider()
            if provider is not None:
                key = "affix_prefix" if kind.value == "prefix" else "affix_suffix"
                icon = provider.for_key(key)
            editor = AffixCompositeEditor(
                parent,
                kind=kind,
                is_integer=is_integer_json_type(item.json_type),
                mru_items=mru_items,
            )
        case JsonType.INTEGER:
            editor = QBigIntSpinBox(parent)
        case JsonType.FLOAT:
            editor = QMpqSpinBox(parent, item.value, allow_fraction=False)
        case JsonType.RAW_FLOAT:
            # Unsupported numeric literal: edit as plain raw text and warn the
            # user (once, when the editor opens) about the unsupported state.
            reason = item.value.reason if isinstance(item.value, RawNumericValue) else REASON_UNKNOWN
            delegate._context_for(parent).warn_raw_numeric_edit(parent, reason=reason)
            editor = RawNumericLineEdit(parent)
        case JsonType.PERCENT:
            current = item.value if isinstance(item.value, mpq) else safe_mpq_from_any(item.value)
            points = current * 100 if current is not None else mpq("0")
            # Ordinary entry uses 0..100, but a converted out-of-range value
            # must open without being clamped and commit unchanged.
            editor = QMpqSpinBox(
                parent,
                suffix="%",
                minimum=min(mpq("0"), points),
                maximum=max(mpq("100"), points),
                single_step=mpq("0.1"),
                allow_fraction=False,
            )
        case JsonType.BOOLEAN:
            editor = QComboBox(parent)
            editor.addItem("true", True)
            editor.addItem("false", False)
        case _ if item.json_type in TEXT_LINE_FAMILY:
            text_len = len(str(item.value or ""))
            limit = get_string_edit_warning_limit_chars()
            if not _confirm_large_text_edit(
                delegate,
                parent,
                text_len=text_len,
                limit=limit,
                title="Large string value",
                kind="String value",
            ):
                _notify_status(delegate, parent, "String edit cancelled", 2000)
                return None
            editor = _CapsLockSafeLineEdit(parent)
        case JsonType.SECRET_LINE:
            editor = _SecretLineEdit(parent)
        case JsonType.DATE | JsonType.TIME | JsonType.DATETIME | JsonType.DATETIMEZONE | JsonType.DATETIMEUTC:
            editor = BetterDateTimeEditor(parent)
        case _ if item.json_type in TEXT_MULTI_FAMILY:
            text_len = len(str(item.value or ""))
            limit = get_multiline_edit_warning_limit_chars()
            if not _confirm_large_text_edit(
                delegate,
                parent,
                text_len=text_len,
                limit=limit,
                title="Large multiline text",
                kind="Multiline value",
            ):
                _notify_status(delegate, parent, "Multiline edit cancelled", 2000)
                return None
            pidx = QPersistentModelIndex(index)

            def _save_multiline(text: str) -> None:
                if pidx.isValid():
                    _commit(delegate, pidx, text, Qt.ItemDataRole.EditRole, host=parent)

            QMultilineDialog(parent=parent, text=str(item.value or ""), callback=_save_multiline).open()
            return None
        case JsonType.SECRET_TEXT:
            text_len = len(str(item.value or ""))
            limit = get_multiline_edit_warning_limit_chars()
            if not _confirm_large_text_edit(
                delegate,
                parent,
                text_len=text_len,
                limit=limit,
                title="Large secret text",
                kind="Secret value",
            ):
                _notify_status(delegate, parent, "Secret text edit cancelled", 2000)
                return None

            pidx = QPersistentModelIndex(index)

            def _save_secret_text(text: str) -> None:
                if pidx.isValid():
                    _commit(delegate, pidx, text, Qt.ItemDataRole.EditRole, host=parent)

            dlg = QMultilineDialog(
                parent=parent, text=str(item.value or ""), sensitive=True, callback=_save_secret_text
            )
            dlg.setWindowTitle("Edit Secret Text")
            dlg.open()
            return None
        case JsonType.COLOR_RGB | JsonType.COLOR_RGBA:
            pidx = QPersistentModelIndex(index)
            initial = parse_color(item.value if isinstance(item.value, str) else "") or parse_color("#000000")
            target_type = item.json_type
            with_alpha = item.json_type is JsonType.COLOR_RGBA

            def _on_color_selected(selected) -> None:
                if not pidx.isValid():
                    return
                text = color_to_html(selected, target_type)
                _commit(delegate, pidx, text, Qt.ItemDataRole.EditRole, host=parent)

            dialog = create_color_picker(
                parent,
                initial=initial,
                with_alpha=with_alpha,
                title="Pick color (RGBA)" if with_alpha else "Pick color (RGB)",
                callback=_on_color_selected,
            )
            # Keep the wrapper alive for the dialog's lifetime; otherwise its
            # callback connections can be collected while the window is open.
            delegate._retain_dialog(dialog)
            dialog.finished.connect(lambda _result, d=dialog: delegate._release_dialog(d))
            dialog.open()
            return None

        case JsonType.BYTES:
            facets = detect_binary_facets(item.value if isinstance(item.value, str) else "")
            if facets is None:
                _notify_status(delegate, parent, "Decode failed: invalid base64 payload", 4000)
                return None
            try:
                decoded = decode_bytes(item.value, facets.content, facets.encoding)
            except (ValueError, OSError, zlib.error, binascii.Error) as exc:
                _notify_status(delegate, parent, f"Decode failed: {exc}", 4000)
                return None

            if not _confirm_large_binary_edit(delegate, parent, len(decoded)):
                _notify_status(delegate, parent, "Binary edit cancelled", 2000)
                return None

            pidx = QPersistentModelIndex(index)

            def _save_binary(data: bytes) -> None:
                if not pidx.isValid():
                    return
                encoded = encode_bytes(data, facets.content, facets.encoding)
                _commit(delegate, pidx, encoded, Qt.ItemDataRole.EditRole, host=parent)

            QHexDialog(parent=parent, data=decoded, callback=_save_binary).open()
            return None

        case _:
            raise ValueError(f"Inappropriate `JsonType` in `ValueDelegate.createEditor()`: {item.json_type=}")

    if editor is not None:
        editor.setFont(delegate._apply_monospace_font(editor.font()))
        delegate._mark_editor_open(index)
        if item.json_type in (JsonType.SECRET_LINE, JsonType.SECRET_TEXT):
            _install_secret_watcher(delegate, editor, index)
    return editor


def _install_secret_watcher(delegate: ValueDelegateProtocol, editor: QWidget, index: QModelIndex) -> None:
    watcher = _SecretEditorWatcher(delegate, editor, QPersistentModelIndex(index))
    editor.installEventFilter(watcher)
    for child in editor.findChildren(QWidget):
        child.installEventFilter(watcher)
    delegate._secret_watchers[editor] = watcher


def set_value_editor_data(delegate: ValueDelegateProtocol, editor: QWidget, index: QModelIndex):
    src_idx = _source_index(index)
    item: JsonTreeItem = src_idx.internalPointer()
    value = item.value

    if isinstance(editor, QBigIntSpinBox):
        try:
            editor.setValue(int(value))
        except (TypeError, ValueError):
            editor.setValue(0)
        return

    if isinstance(editor, AffixCompositeEditor):
        normalized = normalize_affix_value(value, item.json_type)
        if normalized is not None:
            editor.set_value(normalized)
        return

    if isinstance(editor, QMpqSpinBox):
        v = value if isinstance(value, mpq) else safe_mpq_from_any(value)
        if v is None:
            v = mpq(0)
        if item.json_type is JsonType.PERCENT:
            v = v * 100
        editor.setValue(v)
        return

    if isinstance(editor, QComboBox):
        editor.setCurrentIndex(0 if bool(value) else 1)
        return

    if isinstance(editor, BetterDateTimeEditor):
        category = _category_for_json_type(item.json_type)
        if category is not None:
            editor.setCategory(category)
        editor.setText(str(value or ""))
        return

    if isinstance(editor, _SecretLineEdit):
        editor.setText("" if value is None else str(value))
        return

    if isinstance(editor, QLineEdit):
        editor.setText("" if value is None else str(value))
        return

    super(type(delegate), delegate).setEditorData(editor, index)


def set_value_model_data(delegate: ValueDelegateProtocol, editor: QWidget, model, index: QModelIndex):
    if isinstance(editor, QBigIntSpinBox):
        _commit(delegate, index, editor.value(), Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, QMpqSpinBox):
        src_idx = _source_index(index)
        item: JsonTreeItem = src_idx.internalPointer()
        value = editor.value()
        if item is not None and item.json_type is JsonType.PERCENT:
            value = value / mpq("100")
        _commit(delegate, index, value, Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, QComboBox):
        _commit(delegate, index, editor.currentData(), Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, BetterDateTimeEditor):
        _commit(delegate, index, editor.text(), Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, _SecretLineEdit):
        _commit(delegate, index, editor.text(), Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, QLineEdit):
        _commit(delegate, index, editor.text(), Qt.ItemDataRole.EditRole, host=editor)
        return

    if isinstance(editor, AffixCompositeEditor):
        candidate = editor.build_value()
        validated = validate_affix_value(candidate)
        if validated is None:
            editor.set_invalid(True)
            return
        editor.set_invalid(False)
        if _commit(delegate, index, validated, Qt.ItemDataRole.EditRole, host=editor):
            mru = delegate._context_for(editor).affix_mru()
            if mru is not None:
                mru.push(validated.kind, validated.affix)
        return

    super(type(delegate), delegate).setModelData(editor, model, index)


def _category_for_json_type(json_type: JsonType) -> DateTimeCategory | None:
    match json_type:
        case JsonType.TIME:
            return DateTimeCategory.Time
        case JsonType.DATE:
            return DateTimeCategory.Date
        case JsonType.DATETIME:
            return DateTimeCategory.DateTime
        case JsonType.DATETIMEZONE:
            return DateTimeCategory.DateTimeWithTZ
        case JsonType.DATETIMEUTC:
            return DateTimeCategory.DateTimeUTC
        case _:
            return None
