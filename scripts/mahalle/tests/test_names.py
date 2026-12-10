import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from build_mahalle import normalize_name, fold_mahalle  # noqa: E402


def test_suffix_and_case():
    assert normalize_name("HEYBELİADA MAHALLESİ") == normalize_name("Heybeliada")


def test_ilce_synonym():
    assert normalize_name("EYÜP") == normalize_name("Eyüpsultan")


def test_turkish_fold():
    assert normalize_name("İÇERENKÖY") == "icerenkoy"


def test_mah_abbreviation_and_spaces():
    assert normalize_name("  Caferağa   Mah. ") == "caferaga"
    assert normalize_name("Kâğıthane") == normalize_name("KAĞITHANE")


def test_mahalle_fold_has_no_ilce_alias():
    assert fold_mahalle("Eyüp") == "eyup"
