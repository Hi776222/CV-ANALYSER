from smart_cv_ml.preprocessing.text import (
    clean_text,
    normalize_for_matching,
    tokenize,
)


def test_clean_text():
    result = clean_text("  Python   Developer\r\n\r\nSQL  ")
    assert result == "Python Developer\n\nSQL"


def test_normalize_french_accents():
    result = normalize_for_matching("Développeur expérimenté")
    assert result == "developpeur experimente"


def test_preserve_technical_terms():
    result = tokenize("Python, C++, C#, .NET and Node.js")
    assert "python" in result
    assert "c++" in result
    assert "c#" in result
    assert ".net" in result
    assert "node.js" in result


def test_empty_input():
    assert clean_text("") == ""
    assert normalize_for_matching("") == ""
    assert tokenize("") == []
