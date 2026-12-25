import unicodedata

import pytest

from trkit import asciify, lower, search_key, slugify, sort_key, title, upper


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("istanbul", "İSTANBUL"),
        ("ığdır", "IĞDIR"),
        ("çiğdem", "ÇİĞDEM"),
        ("şükrü", "ŞÜKRÜ"),
        ("", ""),
    ],
)
def test_upper(value, expected):
    assert upper(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("İSTANBUL", "istanbul"),
        ("IĞDIR", "ığdır"),
        ("ÇİĞDEM", "çiğdem"),
        ("", ""),
    ],
)
def test_lower(value, expected):
    assert lower(value) == expected


def test_upper_lower_differ_from_builtins():
    """The reason this package exists: the built-ins are wrong for Turkish."""
    assert "istanbul".upper() == "ISTANBUL"
    assert upper("istanbul") == "İSTANBUL"

    assert "IĞDIR".lower() != "ığdır"
    assert lower("IĞDIR") == "ığdır"


def test_lower_does_not_emit_combining_dot():
    """'İ'.lower() yields two code points in Python; ours must yield one."""
    assert len("İ".lower()) == 2
    assert lower("İ") == "i"
    assert len(lower("İ")) == 1


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("izmir kuş cenneti", "İzmir Kuş Cenneti"),
        ("IĞDIR ovası", "Iğdır Ovası"),
        ("tek", "Tek"),
        ("", ""),
    ],
)
def test_title(value, expected):
    assert title(value) == expected


def test_title_preserves_whitespace():
    assert title("a  b") == "A  B"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Çiğdem Şahin", "Cigdem Sahin"),
        ("ığdır", "igdir"),
        ("İstanbul", "Istanbul"),
        ("Öğütücü", "Ogutucu"),
        ("abc", "abc"),
    ],
)
def test_asciify(value, expected):
    assert asciify(value) == expected


def test_asciify_returns_only_ascii():
    assert asciify("ĞÜŞİÖÇığüşöç").isascii()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Çığır Açan Şeyler", "cigir-acan-seyler"),
        ("Merhaba  Dünya!", "merhaba-dunya"),
        ("  boşluklu  ", "bosluklu"),
        ("---çok---tire---", "cok-tire"),
        ("Ürün #42", "urun-42"),
        ("", ""),
        ("!!!", ""),
    ],
)
def test_slugify(value, expected):
    assert slugify(value) == expected


def test_slugify_keeps_dotless_capital_i():
    """Regression: folding to ASCII before lower-casing dropped 'I' characters."""
    assert slugify("IĞDIR") == "igdir"
    assert slugify("ISPARTA") == "isparta"


def test_slugify_separator():
    assert slugify("Merhaba Dünya", separator="_") == "merhaba_dunya"
    assert slugify("Merhaba Dünya", separator="") == "merhabadunya"


def test_slugify_output_is_url_safe():
    slug = slugify("Ünlü Şarkıcı: 'Böyle Şeyler' (2026)")
    assert slug.isascii()
    assert all(ch.isalnum() or ch == "-" for ch in slug)
    assert not slug.startswith("-")
    assert not slug.endswith("-")


@pytest.mark.parametrize(
    ("typed", "key"),
    [
        ("SIVI SABUN", "sivi sabun"),
        ("sıvı sabun", "sivi sabun"),
        ("  Sivi\tSabun ", "sivi sabun"),
        ("İPEK", "ipek"),
        ("ıpek", "ipek"),
        ("i\u0307pek", "ipek"),  # what "İpek".lower() leaves behind in Python, PHP and JavaScript
        ("I\u0307pek", "ipek"),  # İ as two characters, the way macOS writes file names
        ("Çiğ Köfte (250 gr)", "cig kofte (250 gr)"),
        ("Hâlâ", "hala"),
        ("ﬁstık", "fistik"),
        ("Straße", "strasse"),
        ("", ""),
    ],
)
def test_search_key(typed, key):
    assert search_key(typed) == key
    assert search_key(key) == key


def test_search_key_finds_part_of_a_name():
    assert search_key("KLİNİĞİ") in search_key("Işık Kliniği")


def test_dotted_i_written_as_two_characters():
    assert lower("I\u0307ZMI\u0307R") == "izmir"
    assert upper("i\u0307zmi\u0307r") == "İZMİR"


def test_sort_key_follows_the_turkish_alphabet():
    alphabet = list("abcçdefgğhıijklmnoöprsştuüvyz")
    assert sorted(reversed(alphabet), key=sort_key) == alphabet
    assert sorted(["b", "a", "A", "Ç"], key=sort_key) == ["A", "a", "b", "Ç"]


def test_sort_key_puts_an_accented_letter_with_its_base_letter():
    names = ["Hâkim", "kâr", "Habip", "kaan", "Hakan", "kar", "eda", "élan"]
    expected = ["eda", "élan", "Habip", "Hakan", "Hâkim", "kaan", "kar", "kâr"]
    assert sorted(names, key=sort_key) == expected


def test_letters_stored_as_two_characters():
    names = ["şeker", "su", "çay", "cam", "İzmir", "Iğdır"]
    decomposed = [unicodedata.normalize("NFD", name) for name in names]
    in_order = [unicodedata.normalize("NFC", n) for n in sorted(decomposed, key=sort_key)]
    assert in_order == ["cam", "çay", "Iğdır", "İzmir", "su", "şeker"]
    assert title("i\u0307zmir") == "İzmir"
