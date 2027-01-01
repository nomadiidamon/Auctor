import json

import pytest

from Auctor.Scriptor.Fences import FenceFormat, convert_content, convert_fences, find_fences

TYPED_DATA = {
    "name": "x y",
    "count": 3,
    "ratio": 1.5,
    "big": 10**20,
    "neg": -7,
    "flag": True,
    "off": False,
    "nothing": None,
    "items": [1, "a", None, {"k": [True]}],
    "table": {"k": 1, "inner": {"deep": [1, 2]}},
    "looks_int": "int:5",
    "looks_null": "null:",
    "looks_json": "json:[1]",
    "multiline": "a\nb",
    "empty": "",
    "quote": "it's",
    "unicode": "caf\u00e9",
}


@pytest.mark.parametrize("target", [FenceFormat.INI, FenceFormat.ENV])
def test_typed_round_trip(target):
    text = convert_content(json.dumps(TYPED_DATA), target, typed=True)
    back = convert_content(text, FenceFormat.JSON, source=target, typed=True)
    assert json.loads(back) == TYPED_DATA


@pytest.mark.parametrize("target", [FenceFormat.INI, FenceFormat.ENV])
def test_typed_round_trip_preserves_python_types(target):
    text = convert_content(json.dumps(TYPED_DATA), target, typed=True)
    back = json.loads(convert_content(text, FenceFormat.JSON, source=target, typed=True))
    for key in ("count", "big", "neg"):
        assert type(back[key]) is int
    assert type(back["ratio"]) is float
    assert back["flag"] is True and back["off"] is False
    assert back["nothing"] is None


def test_typed_markers_visible_in_output():
    env = convert_content(
        '{"n": 1, "f": 0.5, "b": true, "z": null, "s": "plain", "t": "int:1"}', FenceFormat.ENV, typed=True
    )
    assert env == "n=int:1\nf=float:0.5\nb=bool:true\nz=null:\ns=plain\nt=str:int:1\n"


def test_typed_ini_layout():
    ini = convert_content('{"top": 1, "sec": {"k": [1]}}', FenceFormat.INI, typed=True)
    assert ini == "[DEFAULT]\ntop = int:1\n\n[sec]\nk = json:[1]\n"


def test_typed_allows_what_untyped_rejects():
    assert convert_content('{"a": [1]}', FenceFormat.ENV, typed=True) == "a='json:[1]'\n"
    deep = convert_content('{"a": {"b": {"c": 1}}}', FenceFormat.INI, typed=True)
    assert json.loads(convert_content(deep, FenceFormat.JSON, source=FenceFormat.INI, typed=True)) == {
        "a": {"b": {"c": 1}}
    }


def test_typed_ini_to_env_and_back():
    ini = "[DEFAULT]\nn = int:2\nflag = bool:false\n"
    env = convert_content(ini, FenceFormat.ENV, source=FenceFormat.INI, typed=True)
    assert env == "n=int:2\nflag=bool:false\n"
    assert convert_content(env, FenceFormat.INI, source=FenceFormat.ENV, typed=True) == ini


def test_typed_jsonl_through_env():
    env = convert_content('{"a": 1, "b": [true]}', FenceFormat.ENV, typed=True)
    assert convert_content(env, FenceFormat.JSON_LINES, source=FenceFormat.ENV, typed=True) == '{"a": 1, "b": [true]}\n'


def test_typed_fence_conversion_and_document():
    doc = '```json\n{"n": 1, "ok": true}\n```\n'
    typed_doc = convert_fences(doc, FenceFormat.ENV, typed=True)
    assert typed_doc == "```env\nn=int:1\nok=bool:true\n```\n"
    back = convert_fences(typed_doc, FenceFormat.JSON, typed=True)
    assert json.loads(find_fences(back)[0].content) == {"n": 1, "ok": True}


def test_typed_invalid_markers_raise():
    for line in ("a=int:x\n", "a=bool:yes\n", "a=json:{\n"):
        with pytest.raises(ValueError):
            convert_content(line, FenceFormat.JSON, source=FenceFormat.ENV, typed=True)


def test_markers_ignored_when_not_typed():
    back = json.loads(convert_content("a=int:1\n", FenceFormat.JSON, source=FenceFormat.ENV))
    assert back == {"a": "int:1"}


def test_typed_float_edge_values():
    data = {"a": 1e300, "b": -0.0, "c": float("inf")}
    env = convert_content(json.dumps(data), FenceFormat.ENV, source=FenceFormat.JSON, typed=True)
    assert json.loads(convert_content(env, FenceFormat.JSON, source=FenceFormat.ENV, typed=True)) == data


def test_typed_ignored_for_text_and_json_targets():
    assert convert_content("a=1\n", FenceFormat.TEXT, source=FenceFormat.ENV, typed=True) == "a=1\n"
    assert convert_content('{"a": 1}', FenceFormat.JSON_LINES, typed=True) == '{"a": 1}\n'
