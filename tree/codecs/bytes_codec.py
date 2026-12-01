import base64
import gzip
import zlib

from tree.inference_limits import canonical_core, decode_core
from tree.types import JsonType, is_urlsafe


def decode_bytes(b64string: str, json_type: JsonType) -> bytes:
    """Decode a binary value, normalising whitespace and optional padding."""
    core = canonical_core(b64string) if b64string else ""
    raw = decode_core(core, urlsafe=is_urlsafe(json_type)) if core else b""

    if json_type in (JsonType.ZLIB, JsonType.ZLIB_URL):
        return zlib.decompress(raw)
    if json_type in (JsonType.GZIP, JsonType.GZIP_URL):
        return gzip.decompress(raw)
    return raw


def encode_bytes(edited_data: bytes, json_type: JsonType) -> str:
    """Compress when needed and encode with the subtype's alphabet."""
    if json_type in (JsonType.ZLIB, JsonType.ZLIB_URL):
        edited_data = zlib.compress(edited_data)
    elif json_type in (JsonType.GZIP, JsonType.GZIP_URL):
        edited_data = gzip.compress(edited_data)

    encoder = base64.urlsafe_b64encode if is_urlsafe(json_type) else base64.b64encode
    return encoder(edited_data).decode("ascii")
