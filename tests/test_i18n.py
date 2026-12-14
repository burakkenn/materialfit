"""Both languages are complete: a new Turkish text without its English fails here, by name."""
import ast
import io
import re
from pathlib import Path

import pytest
from openpyxl import load_workbook

from server import i18n
from tests.test_api_analyze import make_client, sample_req
from tests.test_api_average import body

ROOT = Path(__file__).resolve().parent.parent
TURKISH = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
MESSAGE_CALLS = {"Note", "InputError", "ValueError", "RuntimeError", "_wrong_column", "message", "error_response"}
SAMPLE = "7"  # stands for any value inside a message
# internal words: identifiers the screen never shows, and the words the file reader looks for in column names
INTERNAL = {"uyarı", "varsayılan", "kullanıcı", "yüzde", "ortalaması", "karışımı"}
READER_FILES = {"meta.py", "units.py"}
READER_WORDS = {"birim şekil", "yük", "süre", "gerilme", "uzama", "kuvvet"}


def rendered(node) -> str | None:
    """The text of a literal, f-string or sum of them, with SAMPLE in place of every value."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) else SAMPLE for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = rendered(node.left), rendered(node.right)
        return None if a is None and b is None else (a or SAMPLE) + (b or SAMPLE)
    return None


def source_texts():
    files = [*ROOT.glob("materialfit/*.py"), *ROOT.glob("server/*.py"), ROOT / "launcher.pyw"]
    for path in files:
        if path.name in READER_FILES or path.name == "i18n.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        skip = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                skip.add(id(n.value))  # docstring
            if isinstance(n, (ast.JoinedStr, ast.BinOp)) and rendered(n) is not None:
                skip |= {id(c) for c in ast.walk(n) if c is not n}
        for n in ast.walk(tree):
            text = rendered(n) if id(n) not in skip else None
            if text and TURKISH.search(text) and text not in INTERNAL | READER_WORDS:
                yield f"{path.name}:{n.lineno}", text
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") in MESSAGE_CALLS:
                for arg in n.args:
                    text = rendered(arg)
                    if text and " " in text:
                        yield f"{path.name}:{n.lineno}", text


# texts built from parts, as they really come out
PARTS = {
    "Y sütunu kuvvet (7)": "Seçilen Y sütunu kuvvet (kN); bu dosya için üstteki 'Kuvvet–Uzama' modunu seç.",
    "X sütunu uzama (7), birim şekil değil":
        "Seçilen X sütunu uzama (mm), birim şekil değil; bu dosya için üstteki 'Kuvvet–Uzama' modunu seç.",
    "Y sütunu gerilme (7)": "Seçilen Y sütunu gerilme (MPa); bu dosya için üstteki 'Gerilme–Birim şekil' modunu seç.",
    "Seçilen 7; bu dosya için üstteki '7' modunu seç.":
        "Seçilen Y sütunu kuvvet (kN); bu dosya için üstteki 'Kuvvet–Uzama' modunu seç.",
}


def is_translated(text: str) -> bool:
    text = PARTS.get(text.strip(), text.strip()).replace("Swift–Voce 7", "Swift–Voce ortalaması")
    text = re.sub(r"hesaplandı\.7$", "hesaplandı.", text)  # {how}: checked on its own
    # a sentence added to the end of another message is looked up behind one
    return any(i18n.tr("en", s) != s for s in (text, f"Kopma sonrası veri kesildi. {text}"))


def test_every_turkish_text_in_the_code_has_english():
    missing = sorted({f"{where}  {text!r}" for where, text in source_texts() if not is_translated(text)})
    assert not missing, "i18n/en.json is missing:\n" + "\n".join(missing)


def test_english_texts_are_english_and_keep_every_value():
    for key, en in i18n.entries().items():
        assert en.strip(), key
        assert not TURKISH.search(i18n.HOLE.sub("", en)), f"Turkish left in: {en}"
        assert sorted(m[2] for m in i18n.HOLE.finditer(key)) == sorted(m[2] for m in i18n.HOLE.finditer(en)), key


@pytest.mark.parametrize("tr, en", [
    ("Hollomon uydurulamadı: Hollomon için yeterli plastik veri yok.",
     "Hollomon could not be fitted: Not enough plastic data for the Hollomon fit."),
    ("3 boşaltma–yükleme döngüsü ayıklandı; akma, UTS ve pekleşme kesintisiz eğriden hesaplandı. "
     "E boşaltma eğimlerinden alınacak.",
     "3 unloading–reloading cycle(s) were removed; yield, UTS and strain hardening were calculated from the "
     "continuous curve. E will be taken from the unloading slopes."),
    ("Sütun 3 (mm)", "Column 3 (mm)"),
    ("my own text", "my own text"),
])
def test_finished_sentences(tr, en):
    assert i18n.tr("en", tr) == en
    assert i18n.tr("tr", tr) == tr


def test_user_names_are_never_translated():
    assert i18n.column("en", "tahmin") == "tahmin"  # a column the user happened to call this
    assert "'yok'" in i18n.tr("en", "Ekstensometre verisi bir noktada bitiyor (çıkarılmış); eğri oradan 'yok' sütunuyla "
                                    "birleştirildi (ölçek 1.2). Bu kısım makine uzaması olduğu için yaklaşık.")


def cells(content: bytes) -> list:
    wb = load_workbook(io.BytesIO(content))
    return [[c for c in row] for ws in wb for row in ws.iter_rows(values_only=True)]


@pytest.mark.parametrize("several", [False, True])
def test_english_workbook_has_the_same_numbers_and_no_turkish(tmp_path, several):
    c = make_client(tmp_path)
    if several:
        req, url = body(c), "/api/average/summary"
        req["specimens"][1].update(mode="force_extension", A0=None, L0=50)  # one that cannot be calculated
    else:
        req, url = {**sample_req(c), "E_fixed": 205_000}, "/api/export/summary"
    tr, en = (cells(c.post(url, json={**req, "title": "B1", "lang": lang}).content) for lang in ("tr", "en"))
    numbers = lambda rows: [[v for v in r if isinstance(v, (int, float))] for r in rows]  # noqa: E731
    assert numbers(tr) == numbers(en)
    own = {req.get("x_col"), req.get("y_col"), *(s[k] for s in req.get("specimens", []) for k in ("x_col", "y_col"))}
    left = [v for r in en for v in r if isinstance(v, str) and v not in own and TURKISH.search(v)]
    assert left == []
    assert any(v == "Elongation after fracture" for r in en for v in r)
