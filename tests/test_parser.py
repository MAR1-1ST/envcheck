from envcheck.parser import parse_text


def test_basic_and_comments():
    env = parse_text("# comment\n\nA=1\nB = two \n")
    assert env.as_dict() == {"A": "1", "B": "two"}
    assert [e.line for e in env.entries] == [3, 4]
    assert env.issues == []


def test_export_prefix_and_quotes():
    env = parse_text("export A='x y'\nB=\"line\\nnext\"\nC=`tick`\n")
    assert env.as_dict() == {"A": "x y", "B": "line\nnext", "C": "tick"}


def test_inline_comment_only_after_space():
    env = parse_text("URL=http://x/#frag\nN=5 # five\nQ='a # b'\n")
    assert env.as_dict() == {"URL": "http://x/#frag", "N": "5", "Q": "a # b"}


def test_empty_value():
    assert parse_text("EMPTY=\nQ=''\n").as_dict() == {"EMPTY": "", "Q": ""}


def test_bad_lines_are_reported_not_fatal():
    env = parse_text("GOOD=1\njust words\n1BAD=2\nU='open\n")
    assert env.as_dict() == {"GOOD": "1", "U": "open"}
    assert [i.line for i in env.issues] == [2, 3, 4]


def test_keys_keep_first_order_and_last_value_wins():
    env = parse_text("A=1\nB=2\nA=3\n")
    assert env.keys() == ["A", "B"]
    assert env.as_dict()["A"] == "3"
