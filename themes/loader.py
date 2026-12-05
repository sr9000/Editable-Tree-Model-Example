from __future__ import annotations

import logging
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

import yaml
from PySide6.QtGui import QColor

from themes._defaults import DARK_DEFAULT, LIGHT_DEFAULT
from themes.spec import Palette, ThemeSpec, TypeStyle, ValidationStyle
from tree.types import PSEUDO_TEXT_PARENT, JsonType

LOGGER = logging.getLogger(__name__)

_TYPE_KEYS: dict[str, JsonType] = {
    "integer": JsonType.INTEGER,
    "float": JsonType.FLOAT,
    "raw_float": JsonType.RAW_FLOAT,
    "percent": JsonType.PERCENT,
    "int_currency": JsonType.INTEGER_CURRENCY,
    "int_units": JsonType.INTEGER_UNITS,
    "float_currency": JsonType.FLOAT_CURRENCY,
    "float_units": JsonType.FLOAT_UNITS,
    "boolean": JsonType.BOOLEAN,
    "string": JsonType.STRING,
    "unicode": JsonType.UNICODE,
    "multiline": JsonType.MULTILINE,
    "text": JsonType.TEXT,
    "secret_line": JsonType.SECRET_LINE,
    "secret_text": JsonType.SECRET_TEXT,
    "empty_string": JsonType.EMPTY_STRING,
    "empty_multiline": JsonType.EMPTY_MULTILINE,
    "ws_string": JsonType.WS_STRING,
    "ws_unicode": JsonType.WS_UNICODE,
    "ws_multiline": JsonType.WS_MULTILINE,
    "ws_text": JsonType.WS_TEXT,
    "date": JsonType.DATE,
    "time": JsonType.TIME,
    "datetime": JsonType.DATETIME,
    "datetimeutc": JsonType.DATETIMEUTC,
    "datetimezone": JsonType.DATETIMEZONE,
    "bytes": JsonType.BYTES,
    "rgb": JsonType.COLOR_RGB,
    "rgba": JsonType.COLOR_RGBA,
    "null": JsonType.NULL,
    "object": JsonType.OBJECT,
    "array": JsonType.ARRAY,
}


# Legacy binary theme keys accepted for one release.  They aliased the six
# binary JsonType members; now they all select the single ``bytes`` style.
_LEGACY_BINARY_KEYS = frozenset({"zlib", "gzip", "bytes_url", "zlib_url", "gzip_url"})


def _resolve_type_key(raw_key: str, *, context: str) -> JsonType | None:
    key = raw_key.casefold()
    if key in _LEGACY_BINARY_KEYS:
        LOGGER.warning(
            "Theme %s key '%s' is deprecated; use 'bytes' (content and encoding are derived facets)",
            context,
            raw_key,
        )
        return JsonType.BYTES
    return _TYPE_KEYS.get(key)


class ThemeLoadError(ValueError):
    pass


def _copy_color(value: QColor | None) -> QColor | None:
    return None if value is None else QColor(value)


def _parse_color(value: Any, *, key: str) -> QColor:
    if not isinstance(value, str):
        raise ThemeLoadError(f"Invalid color for '{key}': {value!r}")
    color = QColor(value)
    if not color.isValid():
        raise ThemeLoadError(f"Invalid color for '{key}': {value!r}")
    return color


def _as_mapping(value: Any, *, key: str) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if value is None:
        return {}
    LOGGER.warning("Theme key '%s' should be a mapping; ignoring invalid value", key)
    return {}


def _as_mode(value: Any) -> Literal["light", "dark"]:
    if value not in {"light", "dark"}:
        raise ThemeLoadError(f"Invalid mode: {value!r}")
    return value


def _pick_base_default(mode: Literal["light", "dark"], mode_default: ThemeSpec) -> ThemeSpec:
    if mode_default.mode == mode:
        return mode_default
    return DARK_DEFAULT if mode == "dark" else LIGHT_DEFAULT


def _merge_validation_style(val_data: dict[str, Any], base: ValidationStyle) -> ValidationStyle:
    def _opt(key: str, base_val: QColor | None) -> QColor | None:
        if key in val_data:
            return _parse_color(val_data[key], key=f"palette.validation.{key}")
        return _copy_color(base_val)

    return ValidationStyle(
        error_fg=_opt("error_fg", base.error_fg),
        warning_fg=_opt("warning_fg", base.warning_fg),
        error_badge=_opt("error_badge", base.error_badge),
        warning_badge=_opt("warning_badge", base.warning_badge),
    )


def _blend(lhs: QColor, rhs: QColor, weight_rhs: float) -> QColor:
    t = max(0.0, min(1.0, float(weight_rhs)))
    return QColor(
        int(round(lhs.red() * (1.0 - t) + rhs.red() * t)),
        int(round(lhs.green() * (1.0 - t) + rhs.green() * t)),
        int(round(lhs.blue() * (1.0 - t) + rhs.blue() * t)),
        int(round(lhs.alpha() * (1.0 - t) + rhs.alpha() * t)),
    )


def _derive_alternate_bg(base: QColor, *, mode: Literal["light", "dark"], accent: QColor, selection: QColor) -> QColor:
    if mode == "light":
        warmed = _blend(base, accent, 0.08)
        return warmed.darker(106)
    cool = _blend(base, selection, 0.14)
    return cool.lighter(112)


def _merge_palette(palette_data: dict[str, Any], base: Palette, *, mode: Literal["light", "dark"]) -> Palette:
    val_data = _as_mapping(palette_data.get("validation"), key="palette.validation")
    palette_override_keys = {
        "base_fg",
        "base_bg",
        "selection_fg",
        "selection_bg",
        "accent",
        "affix_text",
    }
    has_palette_override = any(key in palette_data for key in palette_override_keys)
    base_bg = (
        _parse_color(palette_data["base_bg"], key="palette.base_bg")
        if "base_bg" in palette_data
        else QColor(base.base_bg)
    )
    accent = (
        _parse_color(palette_data["accent"], key="palette.accent") if "accent" in palette_data else QColor(base.accent)
    )
    selection_bg = (
        _parse_color(palette_data["selection_bg"], key="palette.selection_bg")
        if "selection_bg" in palette_data
        else QColor(base.selection_bg)
    )
    return Palette(
        base_fg=(
            _parse_color(palette_data["base_fg"], key="palette.base_fg")
            if "base_fg" in palette_data
            else QColor(base.base_fg)
        ),
        base_bg=base_bg,
        alternate_bg=(
            _parse_color(palette_data["alternate_bg"], key="palette.alternate_bg")
            if "alternate_bg" in palette_data
            else (
                _derive_alternate_bg(base_bg, mode=mode, accent=accent, selection=selection_bg)
                if has_palette_override
                else QColor(base.alternate_bg)
            )
        ),
        selection_fg=(
            _parse_color(palette_data["selection_fg"], key="palette.selection_fg")
            if "selection_fg" in palette_data
            else QColor(base.selection_fg)
        ),
        selection_bg=selection_bg,
        accent=accent,
        affix_text=(
            _parse_color(palette_data["affix_text"], key="palette.affix_text")
            if "affix_text" in palette_data
            else _copy_color(base.affix_text)
        ),
        validation=_merge_validation_style(val_data, base.validation),
    )


def _merge_style(style_data: dict[str, Any], base: TypeStyle, *, key_prefix: str) -> TypeStyle:
    fg = _parse_color(style_data["fg"], key=f"{key_prefix}.fg") if "fg" in style_data else _copy_color(base.fg)
    bg = _parse_color(style_data["bg"], key=f"{key_prefix}.bg") if "bg" in style_data else _copy_color(base.bg)

    bold = style_data.get("bold", base.bold)
    if not isinstance(bold, bool):
        LOGGER.warning("Theme key '%s.bold' should be bool; keeping default", key_prefix)
        bold = base.bold

    italic = style_data.get("italic", base.italic)
    if not isinstance(italic, bool):
        LOGGER.warning("Theme key '%s.italic' should be bool; keeping default", key_prefix)
        italic = base.italic

    icon = style_data.get("icon", base.icon)
    if icon is not None and not isinstance(icon, str):
        LOGGER.warning("Theme key '%s.icon' should be string; keeping default", key_prefix)
        icon = base.icon

    return TypeStyle(fg=fg, bg=bg, bold=bold, italic=italic, icon=icon)


def _propagate_pseudo_styles(merged: dict[JsonType, TypeStyle]) -> None:
    """Re-sync every pseudo text type with its fully-merged parent style.

    This must run *after* the icon-map application so that icon keys set via
    ``icons.map.string`` propagate to ``EMPTY_STRING``, ``WS_STRING``, etc.
    It also fixes the case where a YAML theme overrides a parent's fg/bg/bold/
    italic — those changes would otherwise remain invisible on the pseudos,
    because ``_merge_types`` seeds pseudos from the base-default snapshot, not
    from the just-merged parent.
    """
    for pseudo, parent in PSEUDO_TEXT_PARENT.items():
        p = merged[parent]
        merged[pseudo] = TypeStyle(
            fg=_copy_color(p.fg),
            bg=_copy_color(p.bg),
            bold=p.bold,
            italic=p.italic,
            icon=p.icon,
        )


def _merge_types(types_data: dict[str, Any], base: ThemeSpec) -> dict[JsonType, TypeStyle]:
    merged: dict[JsonType, TypeStyle] = {}
    for json_type in JsonType:
        merged[json_type] = _merge_style({}, base.types[json_type], key_prefix=f"types.{json_type.value}")

    for raw_key, raw_style in types_data.items():
        if not isinstance(raw_key, str):
            LOGGER.warning("Theme type key %r is not a string; ignoring", raw_key)
            continue

        json_type = _resolve_type_key(raw_key, context="type")
        if json_type is None:
            LOGGER.warning("Unknown JsonType key in theme: %s", raw_key)
            continue

        style_data = _as_mapping(raw_style, key=f"types.{raw_key}")
        merged[json_type] = _merge_style(style_data, base.types[json_type], key_prefix=f"types.{raw_key}")

    return merged


def _parse_icons_block(data: dict[str, Any], *, base_dir: Path | None) -> tuple[tuple[Path, ...], dict[JsonType, str]]:
    icons_data = _as_mapping(data.get("icons"), key="icons")

    raw_paths = icons_data.get("search_paths", [])
    if raw_paths is None:
        raw_paths = []
    if not isinstance(raw_paths, list):
        LOGGER.warning("Theme key 'icons.search_paths' should be a list; ignoring")
        raw_paths = []

    paths: list[Path] = []
    for item in raw_paths:
        if not isinstance(item, str):
            LOGGER.warning("Ignoring non-string icon search path: %r", item)
            continue
        candidate = Path(item)
        if not candidate.is_absolute() and base_dir is not None:
            candidate = (base_dir / candidate).resolve()
        elif candidate.is_absolute():
            candidate = candidate.resolve()
        paths.append(candidate)

    raw_map = icons_data.get("map", {})
    if raw_map is None:
        raw_map = {}
    if not isinstance(raw_map, dict):
        LOGGER.warning("Theme key 'icons.map' should be a mapping; ignoring")
        raw_map = {}

    mapped_icons: dict[JsonType, str] = {}
    for raw_key, raw_value in raw_map.items():
        if not isinstance(raw_key, str):
            LOGGER.warning("Theme icon map key %r is not a string; ignoring", raw_key)
            continue
        json_type = _resolve_type_key(raw_key, context="icon")
        if json_type is None:
            LOGGER.warning("Unknown JsonType key in icons.map: %s", raw_key)
            continue
        if not isinstance(raw_value, str) or not raw_value.strip():
            LOGGER.warning("Theme key 'icons.map.%s' should be a non-empty string; ignoring", raw_key)
            continue
        mapped_icons[json_type] = raw_value.strip()

    return tuple(paths), mapped_icons


def parse_theme_mapping(data: dict, *, mode_default: ThemeSpec, base_dir: Path | None = None) -> ThemeSpec:
    if not isinstance(data, dict):
        raise ThemeLoadError("Theme YAML root must be a mapping")

    if "name" not in data:
        raise ThemeLoadError("Theme is missing required top-level key: name")
    if "mode" not in data:
        raise ThemeLoadError("Theme is missing required top-level key: mode")

    name = data["name"]
    if not isinstance(name, str) or not name.strip():
        raise ThemeLoadError("Theme key 'name' must be a non-empty string")

    mode = _as_mode(data["mode"])
    base_default = _pick_base_default(mode, mode_default)

    palette_data = _as_mapping(data.get("palette"), key="palette")
    types_data = _as_mapping(data.get("types"), key="types")
    icon_search_paths, icon_map = _parse_icons_block(data, base_dir=base_dir)
    merged_types = _merge_types(types_data, base_default)

    for json_type, icon_key in icon_map.items():
        style = merged_types[json_type]
        if style.icon is None:
            merged_types[json_type] = TypeStyle(
                fg=style.fg,
                bg=style.bg,
                bold=style.bold,
                italic=style.italic,
                icon=icon_key,
            )

    # Re-sync pseudo text types (EMPTY_*, WS_*) from their now-fully-resolved
    # parent styles, covering both icon keys and any YAML color overrides.
    _propagate_pseudo_styles(merged_types)

    return ThemeSpec(
        name=name,
        mode=mode,
        palette=_merge_palette(palette_data, base_default.palette, mode=mode),
        types=MappingProxyType(merged_types),
        icon_search_paths=icon_search_paths,
    )


def load_theme_yaml(path: Path, *, mode_default: ThemeSpec) -> ThemeSpec:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ThemeLoadError(f"Invalid YAML in {path}: {exc}") from exc
    except OSError as exc:
        raise ThemeLoadError(f"Unable to read theme file: {path}") from exc

    if loaded is None:
        loaded = {}
    if not isinstance(loaded, dict):
        raise ThemeLoadError("Theme YAML root must be a mapping")

    return parse_theme_mapping(loaded, mode_default=mode_default, base_dir=path.resolve().parent)
