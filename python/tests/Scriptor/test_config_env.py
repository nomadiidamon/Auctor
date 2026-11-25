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
	assert get_value(content, "MODE") is None