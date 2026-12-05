from PySide6.QtCore import (
    QAbstractItemModel,
    QModelIndex,
    QPersistentModelIndex,
    QPointF,
    QSizeF,
    QSortFilterProxyModel,
    Qt,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QIcon,
    QPainter,
    QPalette,
    QPixmap,
    QTextCharFormat,
    QTextLayout,
    QTextOption,
)
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionViewItem, QTreeView, QWidget

from core.datetime_parsing.enums import DateTimeCategory
from delegates.base import _TextEditorDelegateBase, paint_editor_underlay
from delegates.edit_context import DefaultEditContext, DelegateEditContext
from delegates.formatting.value_formatting import (
    _apply_muted_style,
    _apply_type_style,
    _apply_validation_style,
    format_default,
    format_value,
)
from delegates.validation_badge import draw_severity_badge
from editors.factory import create_value_editor, set_value_editor_data, set_value_model_data
from editors.inline.secret_line import _SecretEditorWatcher
from themes import LIGHT_DEFAULT
from themes.spec import ThemeSpec
from tree.codecs.color_codec import parse_color
from tree.formatting.value_view import FormattedValue, Span
from tree.item import JsonTreeItem
from tree.model_roles import JSON_TYPE_ROLE, VALIDATION_SEVERITY_ROLE
from tree.subtypes import MUTED_SUBTYPES, ValueSubtype, classify_subtype
from tree.types import JsonType

_ELIDE_ELLIPSIS = "\u2026"

# Subtypes whose formatter can emit a muted span. Everything else keeps the
# style's own text painting and never pays for a second formatting pass.
_SPAN_SUBTYPES: frozenset[ValueSubtype] = MUTED_SUBTYPES | frozenset(
    {
        ValueSubtype.ROUND_FLOAT,
        ValueSubtype.NEGATIVE_ROUND,
        ValueSubtype.DT_UTC_TIMEZONE,
        ValueSubtype.DT_MIDNIGHT_TZ,
        ValueSubtype.DT_NAIVE_MIDNIGHT,
        ValueSubtype.DT_UTC_MIDNIGHT,
    }
)


def _char_range(start: int, length: int, fmt: QTextCharFormat) -> QTextLayout.FormatRange:
    fmt_range = QTextLayout.FormatRange()
    fmt_range.start = start
    fmt_range.length = length
    fmt_range.format = fmt
    return fmt_range


def _elided_spans(formatted: FormattedValue, elided: str, mode: Qt.TextElideMode) -> tuple[Span, ...]:
    """Map muted spans onto *elided* text.

    Only right elision keeps the start of the text, so only that mode can
    carry spans over unchanged. Middle and left elision drop the spans rather
    than paint colour over characters they no longer describe.
    """
    if elided == formatted.text:
        return formatted.spans
    if mode == Qt.TextElideMode.ElideRight and elided.endswith(_ELIDE_ELLIPSIS):
        return formatted.clamp(len(elided) - 1).spans
    return ()


def _build_format_ranges(
    elided: str,
    spans: tuple[Span, ...],
    *,
    base_brush: QBrush,
    muted_color: QColor,
    selected: bool,
) -> list[QTextLayout.FormatRange]:
    """Build the per-run formats for a span-painted value.

    The base brush covers the whole string. Muted spans carry the null
    foreground, unless the row is selected, where the selection foreground
    wins for every run.
    """
    base_format = QTextCharFormat()
    base_format.setForeground(base_brush)
    ranges = [_char_range(0, len(elided), base_format)]
    if selected:
        return ranges

    muted_format = QTextCharFormat()
    muted_format.setForeground(muted_color)
    for span in spans:
        ranges.append(_char_range(span.start, span.length, muted_format))
    return ranges


def _tab_adapter_context(host) -> DelegateEditContext:
    """No-op fallback retained as a hard-error breadcrumb.

    Phase 1.2 deletes parent-crawling and wires an explicit context from
    ``documents/tab_setup.py``.  Reaching this fallback means the delegate
    was instantiated without an ``edit_context`` and outside of a host that
    provides one, so the safest behaviour is the bare model fallback.
    """
    return DefaultEditContext()


class ValueDelegate(_TextEditorDelegateBase):
    def __init__(
        self,
        parent=None,
        *,
        theme: ThemeSpec | None = None,
        edit_context: DelegateEditContext | None = None,
    ):
        super().__init__(parent)
        self._theme = theme or LIGHT_DEFAULT
        self._monospace_fields_enabled = False
        self._mono_family = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
        self._secret_watchers: dict[QWidget, _SecretEditorWatcher] = {}
        # Windowed editors (notably the colour picker) are parented to the
        # viewport, but Qt must not let their Python wrapper be collected while
        # they are open or the callback connections die with it.
        self._active_dialogs: set[QWidget] = set()
        self._edit_context: DelegateEditContext | None = edit_context

    # ----- edit-context plumbing -----
    def set_edit_context(self, context: DelegateEditContext | None) -> None:
        self._edit_context = context

    def _context_for(self, host) -> DelegateEditContext:
        if self._edit_context is not None:
            return self._edit_context
        # Transitional: until Phase 1.2 wires an explicit context, derive one
        # from the host widget hierarchy.  Once tab_setup injects a context,
        # this fallback is never reached.
        return _tab_adapter_context(host)

    def set_theme(self, theme: ThemeSpec) -> None:
        self._theme = theme

    def set_monospace_fields_enabled(self, enabled: bool) -> None:
        self._monospace_fields_enabled = bool(enabled)

    def set_monospace_font_family(self, family: str) -> None:
        if family:
            self._mono_family = str(family)

    def _retain_dialog(self, dialog: QWidget) -> None:
        self._active_dialogs.add(dialog)

    def _release_dialog(self, dialog: QWidget) -> None:
        self._active_dialogs.discard(dialog)

    def _apply_monospace_font(self, font: QFont) -> QFont:
        if not self._monospace_fields_enabled:
            return font
        f = QFont(font)
        f.setFamily(self._mono_family)
        f.setStyleHint(QFont.StyleHint.Monospace)
        f.setFixedPitch(True)
        return f

    @staticmethod
    def _source_index(index: QModelIndex | QPersistentModelIndex) -> QModelIndex:
        idx = ValueDelegate._to_index(index)
        model = idx.model()
        if isinstance(model, QSortFilterProxyModel):
            return model.mapToSource(idx)
        return idx

    @staticmethod
    def _format_default(value) -> str:
        return format_default(value)

    @staticmethod
    def _format_value(
        value,
        json_type: JsonType | None,
        *,
        item: JsonTreeItem | None = None,
        show_preview: bool = True,
    ):
        return format_value(value, json_type, item=item, show_preview=show_preview)

    @staticmethod
    def _coerce_json_type(value) -> JsonType | None:
        if isinstance(value, JsonType):
            return value
        if isinstance(value, str):
            try:
                return JsonType(value)
            except ValueError:
                return None
        return None

    def displayText(self, value, locale):  # type: ignore[override]
        return self._format_default(value)

    def _resolve_value(self, index: QModelIndex):
        """Return ``(raw, typed, item)`` for *index* without formatting it."""
        source_index = self._source_index(index)
        item = source_index.internalPointer() if source_index.isValid() else None
        # Read raw value and type directly from the tree item when possible.
        # This avoids the Qt QVariant round-trip that silently overflows for
        # arbitrarily-large Python integers (bigints > 8-byte signed int limit).
        if isinstance(item, JsonTreeItem):
            raw = item.data(source_index.column())
            json_type = item.json_type
        else:
            model = index.model()
            raw = (
                model.data(index, Qt.ItemDataRole.EditRole)
                if model is not None
                else index.data(Qt.ItemDataRole.EditRole)
            )
            json_type = model.data(index, JSON_TYPE_ROLE) if model is not None else index.data(JSON_TYPE_ROLE)
        return raw, self._coerce_json_type(json_type), item if isinstance(item, JsonTreeItem) else None

    @staticmethod
    def _show_preview(index: QModelIndex, typed: JsonType | None, widget: QWidget | None) -> bool:
        if typed in (JsonType.ARRAY, JsonType.OBJECT) and isinstance(widget, QTreeView):
            return not widget.isExpanded(index.siblingAtColumn(0))
        return True

    def _formatted_for(self, index: QModelIndex, widget: QWidget | None):
        """Resolve the raw value and return its shared formatted representation."""
        raw, typed, item = self._resolve_value(index)
        formatted = self._format_value(
            raw,
            typed,
            item=item,
            show_preview=self._show_preview(index, typed, widget),
        )
        return formatted, typed, raw

    def _apply_style(
        self,
        option: QStyleOptionViewItem,
        index: QModelIndex,
        formatted: FormattedValue,
        typed: JsonType | None,
        raw,
    ) -> None:
        super().initStyleOption(option, index)
        option.text = formatted.text
        if typed in (JsonType.COLOR_RGB, JsonType.COLOR_RGBA) and isinstance(raw, str):
            swatch = self._color_swatch_icon(raw, option)
            if swatch is not None:
                option.icon = swatch
                option.features |= QStyleOptionViewItem.ViewItemFeature.HasDecoration
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if typed is not None:
            _apply_type_style(
                option,
                self._theme.types[typed],
                selected=selected,
                allow_background=True,
            )
        # Validation wins over the muted appearance; selection wins over both
        # foregrounds but the style still supplies the selection colour.
        severity = index.data(VALIDATION_SEVERITY_ROLE)
        if severity is not None:
            _apply_validation_style(
                option,
                self._theme.palette.validation,
                severity,
                selected=selected,
            )
        elif formatted.whole_muted:
            _apply_muted_style(
                option,
                self._theme.types[JsonType.NULL],
                selected=selected,
                base_fg=self._theme.palette.base_fg,
            )
        option.font = self._apply_monospace_font(option.font)

    def initStyleOption(self, option: QStyleOptionViewItem, index: QModelIndex) -> None:  # type: ignore[override]
        formatted, typed, raw = self._formatted_for(index, option.widget)
        self._apply_style(option, index, formatted, typed, raw)

    def paint(self, painter, option, index) -> None:  # type: ignore[override]
        if self._is_editor_open(index):
            idx = self._to_index(index)
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, idx)
            paint_editor_underlay(painter, opt, option.widget)
            return
        severity = index.data(VALIDATION_SEVERITY_ROLE)
        if severity is not None:
            idx = self._to_index(index)
            opt = QStyleOptionViewItem(option)
            self.initStyleOption(opt, idx)
            draw_severity_badge(painter, opt, severity, self._theme)
            return
        raw, typed, item = self._resolve_value(index)
        child_count = item.child_count() if item is not None and typed in (JsonType.ARRAY, JsonType.OBJECT) else 0
        if typed is None or classify_subtype(typed, raw, child_count) not in _SPAN_SUBTYPES:
            # Values that cannot carry a span keep the style's own text painting
            # so selection, focus and font metrics stay unchanged, and no value
            # is formatted twice per paint.
            super().paint(painter, option, index)
            return
        formatted = self._format_value(
            raw,
            typed,
            item=item,
            show_preview=self._show_preview(index, typed, option.widget),
        )
        if not formatted.has_spans():
            super().paint(painter, option, index)
            return
        opt = QStyleOptionViewItem(option)
        self._apply_style(opt, index, formatted, typed, raw)
        self._paint_spanned_value(painter, opt, formatted)

    def _paint_spanned_value(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        formatted: FormattedValue,
    ) -> None:
        """Paint a value with per-span formatting via ``QTextLayout``."""
        style = option.widget.style() if option.widget is not None else QApplication.style()
        background_option = QStyleOptionViewItem(option)
        background_option.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, background_option, painter, option.widget)
        text = formatted.text
        if not text:
            return

        text_rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, option, option.widget)
        if text_rect.isEmpty():
            text_rect = option.rect  # fallback to full cell
        # The native item-view text path insets the sub-element rect by the
        # style's focus-frame margin. Apply the same inset so a spanned value
        # starts at the same x as a plain one.
        text_margin = style.pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, None, option.widget) + 1
        text_rect = text_rect.adjusted(text_margin, 0, -text_margin, 0)
        if text_rect.width() <= 0 or text_rect.height() <= 0:
            return

        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        metrics = QFontMetricsF(option.font)
        elided = metrics.elidedText(text, option.textElideMode, text_rect.width())
        if not elided:
            return

        spans = _elided_spans(formatted, elided, option.textElideMode)
        fg_role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        muted_color = self._theme.types[JsonType.NULL].fg or self._theme.palette.base_fg
        ranges = _build_format_ranges(
            elided,
            spans,
            base_brush=option.palette.brush(fg_role),
            muted_color=muted_color,
            selected=selected,
        )

        text_option = QTextOption()
        text_option.setWrapMode(QTextOption.WrapMode.NoWrap)
        # The layout is positioned as a whole below, so it must not align the
        # line inside the full text rectangle a second time.
        text_option.setAlignment(Qt.AlignmentFlag.AlignLeft)
        if option.direction == Qt.LayoutDirection.RightToLeft:
            text_option.setTextDirection(Qt.LayoutDirection.RightToLeft)

        layout = QTextLayout(elided, option.font)
        layout.setTextOption(text_option)
        layout.setFormats(ranges)
        layout.beginLayout()
        line = layout.createLine()
        line.setLineWidth(text_rect.width())
        line.setPosition(QPointF(0, 0))
        layout.endLayout()

        # Match the style's own text rectangle and baseline instead of adding
        # a manual centring inset: align the layout's natural box inside the
        # sub-element rect and draw at the same ascent as a native line.
        alignment = option.displayAlignment or (Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout_size = QSizeF(line.naturalTextWidth(), line.height()).toSize()
        aligned = QStyle.alignedRect(option.direction, alignment, layout_size, text_rect)
        baseline = aligned.top() + line.ascent()

        painter.save()
        try:
            painter.setClipRect(text_rect)
            layout.draw(painter, QPointF(aligned.left(), baseline - line.ascent()))
        finally:
            painter.restore()

    @staticmethod
    def _color_swatch_icon(value: str, option: QStyleOptionViewItem) -> QIcon | None:
        color = parse_color(value)
        if color is None:
            return None
        size = max(8, min(option.decorationSize.height() or 16, 32))
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        try:
            # Checkerboard for transparency awareness
            if color.alpha() < 255:
                step = max(2, size // 4)
                light = Qt.GlobalColor.white
                dark = Qt.GlobalColor.lightGray
                for y in range(0, size, step):
                    for x in range(0, size, step):
                        painter.fillRect(x, y, step, step, light if ((x // step + y // step) % 2 == 0) else dark)
            painter.fillRect(0, 0, size, size, color)
            painter.setPen(Qt.GlobalColor.black)
            painter.drawRect(0, 0, size - 1, size - 1)
        finally:
            painter.end()
        return QIcon(pixmap)

    @staticmethod
    def _to_index(index: QModelIndex | QPersistentModelIndex) -> QModelIndex:
        if isinstance(index, QPersistentModelIndex):
            return QModelIndex(index)
        return index

    def createEditor(self, parent: QWidget, option: QStyleOptionViewItem, index: QModelIndex) -> QWidget | None:
        return create_value_editor(self, parent, option, index)

    def _finalize_secret_editor(self, editor: QWidget, index: QPersistentModelIndex) -> None:
        if editor is None or not index.isValid():
            return
        self.commitData.emit(editor)
        self.closeEditor.emit(editor, self.EndEditHint.NoHint)

    def destroyEditor(self, editor, index) -> None:  # type: ignore[override]
        watcher = self._secret_watchers.pop(editor, None)
        if watcher is not None:
            watcher.cleanup()
        super().destroyEditor(editor, index)

    def setEditorData(self, editor: QWidget, index: QModelIndex):
        set_value_editor_data(self, editor, index)

    def setModelData(self, editor: QWidget, model: QAbstractItemModel, index: QModelIndex):
        set_value_model_data(self, editor, model, index)
