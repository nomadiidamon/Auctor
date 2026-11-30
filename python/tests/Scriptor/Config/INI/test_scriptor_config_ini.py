import configparser

import pytest

from Auctor.Scriptor.Config.INI import add_entry, get_value, remove_entry, set_value


def test_ini_config_reads_section_values_and_defaults():
	content = "[service]\nenabled = true\n"

	assert get_value(content, "service", "enabled") == "true"
	assert get_value(content, "service", "missing", "fallback") == "fallback"


def test_ini_config_set_preserves_layout_comments_and_unrelated_sections():
	content = "# heading\n[service]\n  enabled : no  ; keep this\nother=1\n\n[other]\nkey = value\n"
	expected = "# heading\n[service]\n  enabled : yes  ; keep this\nother=1\n\n[other]\nkey = value\n"

	assert set_value(content, "service", "enabled", "yes") == expected
	assert content != expected


def test_ini_config_add_and_remove_preserve_other_text():
	content = "[service]\na=1\n\n[other]\nb=2\n"
	added = add_entry(content, "service", "c", "3")

	assert added == "[service]\na=1\nc = 3\n\n[other]\nb=2\n"
	assert remove_entry(added, "service", "c") == content
	assert add_entry(content, "new", "value", "x") == content + "\n[new]\nvalue = x\n"


def test_ini_config_rejects_duplicate_and_missing_options():
	content = "[service]\nkey=value\n"
	with pytest.raises(KeyError):
		add_entry(content, "service", "key", "other")
	with pytest.raises(KeyError):
		set_value(content, "service", "missing", "x")
	with pytest.raises(KeyError):
		remove_entry(content, "service", "missing")


def test_ini_config_reports_malformed_content():
	with pytest.raises(configparser.Error):
		get_value("not an option", "service", "key")


def test_ini_config_workflow_returns_updated_content():
	content = "[service]\nmode=old\n"
	content = set_value(content, "service", "mode", "new")
	content = add_entry(content, "service", "enabled", "yes")
	assert get_value(content, "service", "mode") == "new"
	content = remove_entry(content, "service", "enabled")


def test_ini_config_edits_cover_continuation_lines():
	content = "[s]\na = 1\n  b = 2\nc = 3\n"

	assert get_value(content, "s", "b") is None
	assert set_value(content, "s", "a", "9") == "[s]\na = 9\nc = 3\n"
	assert remove_entry(content, "s", "a") == "[s]\nc = 3\n"
	with pytest.raises(KeyError):
		set_value(content, "s", "b", "x")


def test_ini_config_rejects_injection_through_names_and_values():
	content = "[s]\na=1\n"
	with pytest.raises(ValueError):
		set_value(content, "s", "a", "1\n[x]\nb=2")
	with pytest.raises(ValueError):
		add_entry(content, "s", "b=2\n[x]\nc", "1")
	with pytest.raises(ValueError):
		add_entry(content, "s]\n[x", "b", "1")
	with pytest.raises(ValueError):
		add_entry(content, "s", " padded ", "1")
	assert get_value(content, "service", "enabled") is None