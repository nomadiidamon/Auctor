import pytest

from Auctor.Scriptor.Config.ENV import add_entry, get_value, remove_entry, set_value


def test_env_config_reads_assignments_and_defaults():
    content = "# config\nexport TOKEN = 'old value' # retained\n"

    assert get_value(content, "TOKEN") == "old value"
    assert get_value(content, "MISSING", "fallback") == "fallback"


def test_env_config_set_preserves_prefix_spacing_quotes_comments_and_newlines():
    content = "# config\r\nexport TOKEN = 'old value' # retained\r\nOTHER=1\r\n"
    expected = "# config\r\nexport TOKEN = 'new value' # retained\r\nOTHER=1\r\n"

    assert set_value(content, "TOKEN", "new value") == expected


def test_env_config_add_remove_and_missing_key_errors():
    content = "TOKEN=old\nOTHER=1"
    added = add_entry(content, "NEW_VALUE", "two")

    assert added == "TOKEN=old\nOTHER=1\nNEW_VALUE=two\n"
    assert remove_entry(added, "NEW_VALUE") == content + "\n"
    with pytest.raises(KeyError):
        add_entry(content, "TOKEN", "duplicate")
    with pytest.raises(KeyError):
        set_value(content, "MISSING", "x")
    with pytest.raises(KeyError):
        remove_entry(content, "MISSING")


def test_env_config_rejects_invalid_keys_and_value_types():
    with pytest.raises(ValueError):
        get_value("1TOKEN=x", "1TOKEN")
    with pytest.raises(TypeError):
        set_value("TOKEN=old", "TOKEN", 1)


def test_env_config_workflow_returns_updated_content():
    content = "MODE=old\n"
    content = set_value(content, "MODE", "new")
    content = add_entry(content, "ENABLED", "true")
    assert get_value(content, "MODE") == "new"
    content = remove_entry(content, "MODE")


def test_env_config_set_on_last_line_without_newline():
    assert set_value("A=1", "A", "2") == "A=2"
    assert set_value("X=1\nA=1 # note", "A", "2") == "X=1\nA=2 # note"


def test_env_config_add_to_empty_content_ends_with_newline():
    assert add_entry("", "A", "1") == "A=1\n"


@pytest.mark.parametrize("value", ["1\nB=2", "1\rB=2"])
def test_env_config_rejects_line_breaks_in_values(value):
    with pytest.raises(ValueError):
        set_value("A=1\n", "A", value)
    with pytest.raises(ValueError):
        add_entry("A=1\n", "B", value)


@pytest.mark.parametrize(
    "value",
    ["new value # not a comment?", "a ; b", "  leading", "\tleading", "'wrapped'", '"wrapped"', "'a' # b", "plain"],
)
def test_env_config_values_round_trip(value):
    assert get_value(add_entry("", "A", value), "A") == value
    assert get_value(set_value("A=1\n", "A", value), "A") == value


def test_env_config_quotes_only_when_needed():
    assert add_entry("", "A", "plain") == "A=plain\n"
    assert add_entry("", "A", "x # y") == "A='x # y'\n"
    assert add_entry("", "A", "'x # y") == 'A="\'x # y"\n'


def test_env_config_rejects_unrepresentable_value():
    with pytest.raises(ValueError):
        add_entry("", "A", "'it' # \"x\"")


def test_env_config_quoted_value_keeps_comment_markers():
    content = "A='x # y' # note\n"

    assert get_value(content, "A") == "x # y"
    assert set_value(content, "A", "z ; w") == "A='z ; w' # note\n"


def test_env_config_ignores_form_feed_as_line_break():
    content = "A=1\x0cB=2\n"

    assert get_value(content, "B") is None
    assert get_value(content, "A") == "1\x0cB=2"
    assert get_value(content, "MODE") is None


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_env_config_edits_every_line_ending(newline):
    content = f"A=1{newline}B=2{newline}"

    assert get_value(content, "B") == "2"
    assert set_value(content, "B", "9") == f"A=1{newline}B=9{newline}"
    assert add_entry(content, "C", "3") == f"A=1{newline}B=2{newline}C=3{newline}"
    assert remove_entry(content, "A") == f"B=2{newline}"


def test_env_config_keeps_a_final_carriage_return_in_mixed_endings():
    assert set_value("A=1\r\nB=2\r", "B", "9") == "A=1\r\nB=9\r"
