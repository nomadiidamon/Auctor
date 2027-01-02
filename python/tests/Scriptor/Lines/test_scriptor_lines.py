import pytest

from Auctor.Scriptor.Lines import LineReader


def read_all(reader):
    lines = []
    while (line := reader.read_next_line()) is not None:
        lines.append(line)
    return lines


def test_reads_lines_in_order_keeping_endings():
    reader = LineReader("one\ntwo\nthree\n")

    assert read_all(reader) == ["one\n", "two\n", "three\n"]


def test_last_line_without_terminator_is_returned():
    assert read_all(LineReader("one\ntwo")) == ["one\n", "two"]


def test_trailing_line_break_adds_no_empty_line():
    assert read_all(LineReader("one\n")) == ["one\n"]


def test_empty_text_has_no_lines():
    reader = LineReader("")

    assert reader.is_exhausted
    assert reader.read_next_line() is None
    assert reader.peek_line() is None
    assert reader.line_number == 0


def test_empty_line_is_distinct_from_end_of_text():
    reader = LineReader("a\n\nb")

    assert reader.read_next_line() == "a\n"
    assert reader.read_next_line() == "\n"
    assert reader.read_next_line() == "b"
    assert reader.read_next_line() is None


def test_lone_line_break_is_one_empty_line():
    assert read_all(LineReader("\n")) == ["\n"]
    assert read_all(LineReader("\r\n")) == ["\r\n"]


@pytest.mark.parametrize(
    "text",
    [
        "a\nb\nc\n",
        "a\r\nb\r\nc",
        "a\rb\rc\r",
        "a\r\nb\nc\rd",
        "\n\n\n",
        "\r\r\n\n",
        "no terminator",
        "",
    ],
)
def test_joining_kept_lines_rebuilds_the_text_exactly(text):
    assert "".join(read_all(LineReader(text))) == text


def test_crlf_is_one_terminator_not_two():
    assert read_all(LineReader("a\r\nb\r\n")) == ["a\r\n", "b\r\n"]


def test_lone_cr_ends_a_line():
    assert read_all(LineReader("a\rb")) == ["a\r", "b"]


def test_cr_then_lf_in_separate_lines_are_distinct():
    assert read_all(LineReader("a\r\rb")) == ["a\r", "\r", "b"]


@pytest.mark.parametrize("separator", ["\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"])
def test_other_unicode_separators_do_not_split_lines(separator):
    text = f"a{separator}b\nc"

    assert read_all(LineReader(text)) == [f"a{separator}b\n", "c"]


def test_keepends_false_strips_terminators():
    reader = LineReader("a\r\nb\nc\rd", keepends=False)

    assert read_all(reader) == ["a", "b", "c", "d"]


def test_keepends_false_keeps_blank_lines_and_final_line():
    assert read_all(LineReader("a\n\nb\n", keepends=False)) == ["a", "", "b"]


def test_keepends_false_distinguishes_empty_line_from_end():
    reader = LineReader("\n", keepends=False)

    assert reader.read_next_line() == ""
    assert reader.read_next_line() is None


def test_peek_does_not_advance():
    reader = LineReader("a\nb\n")

    assert reader.peek_line() == "a\n"
    assert reader.peek_line() == "a\n"
    assert reader.line_number == 0
    assert reader.read_next_line() == "a\n"
    assert reader.peek_line() == "b\n"


def test_peek_at_end_returns_none_and_stays_exhausted():
    reader = LineReader("a")
    reader.read_next_line()

    assert reader.peek_line() is None
    assert reader.is_exhausted


def test_line_number_counts_lines_read():
    reader = LineReader("a\nb\nc")

    assert reader.line_number == 0
    reader.read_next_line()
    assert reader.line_number == 1
    reader.read_next_line()
    reader.read_next_line()
    assert reader.line_number == 3


def test_line_number_does_not_grow_at_end_of_text():
    reader = LineReader("a\n")
    reader.read_next_line()

    assert reader.read_next_line() is None
    assert reader.read_next_line() is None
    assert reader.line_number == 1


def test_is_exhausted_turns_true_only_after_last_line_is_read():
    reader = LineReader("a\nb")

    assert not reader.is_exhausted
    reader.read_next_line()
    assert not reader.is_exhausted
    reader.read_next_line()
    assert reader.is_exhausted


def test_reset_returns_to_start():
    reader = LineReader("a\nb\n")
    first_pass = read_all(reader)

    reader.reset()

    assert reader.line_number == 0
    assert not reader.is_exhausted
    assert read_all(reader) == first_pass


def test_reset_on_fresh_reader_is_harmless():
    reader = LineReader("a\n")
    reader.reset()

    assert reader.read_next_line() == "a\n"


def test_readers_over_the_same_text_are_independent():
    text = "a\nb\n"
    one = LineReader(text)
    two = LineReader(text)
    one.read_next_line()

    assert two.peek_line() == "a\n"
    assert two.line_number == 0


def test_multibyte_text_is_split_by_characters():
    assert read_all(LineReader("h\u00e9llo\n\u4e16\u754c\n")) == ["h\u00e9llo\n", "\u4e16\u754c\n"]


@pytest.mark.parametrize("value", [None, b"a\n", 1, ["a"], object()])
def test_non_string_text_raises_type_error(value):
    with pytest.raises(TypeError):
        LineReader(value)


def test_keepends_is_keyword_only():
    with pytest.raises(TypeError):
        LineReader("a", False)


def test_large_text_reads_every_line():
    text = "".join(f"line {number}\n" for number in range(10_000))
    reader = LineReader(text)

    assert len(read_all(reader)) == 10_000
    assert reader.line_number == 10_000
