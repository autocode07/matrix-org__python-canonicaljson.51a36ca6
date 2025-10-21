# -*- coding: utf-8 -*-

# Copyright 2014 OpenMarket Ltd
# Copyright 2018 New Vector Ltd
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import platform

from frozendict import frozendict

__version__ = "1.3.0"


def _default(obj):
    if type(obj) is frozendict:
        # fishing the protected dict out of the object is a bit nasty,
        # but we don't really want the overhead of copying the dict.
        return obj._dict
    raise TypeError(
        "Object of type %s is not JSON serializable" % obj.__class__.__name__
    )


# Declare these in the module scope, but they get configured in
# set_json_library.
_canonical_encoder = None
_pretty_encoder = None


def set_json_library(json_lib):
    """
    Set the underlying JSON library that canonicaljson uses to json_lib.

    Params:
        json_lib: The module to use for JSON encoding. Must have a
            `JSONEncoder` property.
    """
    global _canonical_encoder
    _canonical_encoder = json_lib.JSONEncoder(
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
        default=_default,
    )

    global _pretty_encoder
    _pretty_encoder = json_lib.JSONEncoder(
        ensure_ascii=False, allow_nan=False, indent=4, sort_keys=True, default=_default,
    )


def encode_canonical_json(json_object):
    """Encodes the shortest UTF-8 JSON encoding with dictionary keys
    lexicographically sorted by unicode code point.

    Args:
        json_object (dict): The JSON object to encode.

    Returns:
        bytes encoding the JSON object"""
    s = _canonical_encoder.encode(json_object)
    return s.encode("utf-8")


def iterencode_canonical_json(json_object):
    """Encodes the shortest UTF-8 JSON encoding with dictionary keys
    lexicographically sorted by unicode code point.

    Args:
        json_object (dict): The JSON object to encode.

    Returns:
        generator which yields bytes encoding the JSON object"""
    
    def encode_value(obj):
        if obj is None:
            yield b'null'
        elif obj is True:
            yield b'true'
        elif obj is False:
            yield b'false'
        elif isinstance(obj, int):
            yield str(obj).encode('utf-8')
        elif isinstance(obj, float):
            # Handle special float values
            if obj != obj:  # NaN
                yield b'null'
            elif obj == float('inf'):
                yield b'null'
            elif obj == float('-inf'):
                yield b'null'
            else:
                yield str(obj).encode('utf-8')
        elif isinstance(obj, str):
            # Escape string and wrap in quotes
            escaped = obj.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t').replace('\b', '\\b').replace('\f', '\\f')
            # Handle other control characters
            result = '"'
            for char in escaped:
                if ord(char) < 32:
                    result += f'\\u{ord(char):04x}'
                else:
                    result += char
            result += '"'
            yield result.encode('utf-8')
        elif isinstance(obj, list):
            yield b'['
            for i, item in enumerate(obj):
                if i > 0:
                    yield b','
                yield from encode_value(item)
            yield b']'
        elif isinstance(obj, dict):
            yield b'{'
            # Sort keys lexicographically
            sorted_keys = sorted(obj.keys())
            for i, key in enumerate(sorted_keys):
                if i > 0:
                    yield b','
                yield from encode_value(key)
                yield b':'
                yield from encode_value(obj[key])
            yield b'}'
        else:
            # For any other type, convert to string representation
            yield str(obj).encode('utf-8')
    
    yield from encode_value(json_object)


def encode_pretty_printed_json(json_object):
    """
    Encodes the JSON object dict as human readable UTF-8 bytes.

    Args:
        json_object (dict): The JSON object to encode.

    Returns:
        bytes encoding the JSON object"""

    return _pretty_encoder.encode(json_object).encode("utf-8")


def iterencode_pretty_printed_json(json_object):
    """Encodes the JSON object dict as human readable UTF-8 bytes.

    Args:
        json_object (dict): The JSON object to encode.

    Returns:
        generator which yields bytes encoding the JSON object"""

    for chunk in _pretty_encoder.iterencode(json_object):
        yield chunk.encode("utf-8")


if platform.python_implementation() == "PyPy":  # pragma: no cover
    # pypy ships with an optimised JSON encoder/decoder that is faster than
    # simplejson's C extension.
    import json
else:  # pragma: no cover
    # using simplejson rather than regular json on CPython for backwards
    # compatibility (simplejson on Python 3.5 handles parsing of bytes while
    # the standard library json does not).
    #
    # Note that it seems performance is on par or better using json from the
    # standard library as of Python 3.7.
    import simplejson as json

# Set the JSON library to the backwards compatible version.
set_json_library(json)
