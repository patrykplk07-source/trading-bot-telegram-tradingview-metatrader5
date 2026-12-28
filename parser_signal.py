"""Lecture d'un message du canal : sens, SL, TP1, consignes (close / breakeven)."""
import re
from dataclasses import dataclass
from typing import Optional

NUM = r"(\d{3,6}(?:[.,]\d+)?)"
SEP = r"\s*[:=@\-–.)]*\s*"

DIR_RE = re.compile(r"\b(BUY|SELL|ACHAT|ACHETER|ACHETEZ|VENTE|VENDRE|VENDEZ|LONG|SHORT)\b")
SL_RE = re.compile(r"\b(?:STOP\s*-?\s*LOSS|S/?L)\b" + SEP + NUM)
# "TP 3626", "TP1 3626", "TP 1: 3626", "Take Profit 1 = 3626", "Target 1 3626"
TP_RE = re.compile(r"\b(?:T/?P|TAKE\s*PROFIT|TARGET)\s*(?:(\d)(?!\d))?" + SEP + NUM)
CLOSE_RE = re.compile(r"\b(?:CLOSE\s*(?:NOW|ALL|IT|HERE|TRADE|EARLY|POSITION)?|CLOSED|FERME[RZ]?|FERMONS|EXIT)\b")
BE_RE = re.compile(
    r"\b(?:BREAK\s*-?\s*EVEN|BE|SL\s*(?:TO|@|AT|=|À|A|SUR)?\s*(?:ENTRY|ENTRÉE|ENTREE))\b"
)
# "move SL to BE after TP1" = conditionnel -> inutile ici puisque le bot sort à TP1
BE_CONDITIONNEL_RE = re.compile(r"\b(?:AFTER|APRÈS|APRES|ONCE|WHEN|QUAND|DÈS|DES)\s+(?:THE\s+)?TP")

# Un signal = la 1re ligne est un ordre net ("Sell Gold Now", "XAUUSD BUY 3600 - 3595").
# Une phrase qui contient juste "buy" ou "sell" n'ouvre PAS de position.
_S = r"(?:BUY|SELL|ACHAT|ACHETER|ACHETEZ|VENTE|VENDRE|VENDEZ|LONG|SHORT)"
_OR = r"(?:GOLD|XAU\s*/?\s*USD|XAU|OR)"
_NOW = r"(?:\s+(?:NOW|MAINTENANT))"
_PRIX = r"(?:\s*[@:]?\s*\d{3,6}(?:[.,]\d+)?(?:\s*[-–/]\s*\d{3,6}(?:[.,]\d+)?)?)?"
ORDRE = rf"(?:{_S}\s+{_OR}{_NOW}?|{_OR}\s+{_S}{_NOW}?|{_S}{_NOW}(?:\s+{_OR})?)"
SIGNAL_RE = re.compile(rf"{ORDRE}{_PRIX}")
SIGNAL_1LIGNE_RE = re.compile(rf"{ORDRE}{_PRIX}\s+(?:SL|S/L|STOP|TP|T/P|TAKE)\b.*")
CLOSE_SEUL_RE = re.compile(r"CLOSE\s+(?:NOW|ALL|IT|TRADE|POSITION)S?\b.*")

BUY_WORDS = {"BUY", "ACHAT", "ACHETER", "ACHETEZ", "LONG"}


@dataclass
class Analyse:
    direction: Optional[str] = None  # "BUY" / "SELL"
    sl: Optional[float] = None
    tp1: Optional[float] = None
    close: bool = False
    be: bool = False
    signal: bool = False       # vrai ordre d'entrée
    close_seul: bool = False   # message séparé du type "Close now"


def _f(s: str) -> float:
    return float(s.replace(",", "."))


def analyser(text: str) -> Analyse:
    a = Analyse()
    if not text:
        return a
    t = text.upper()
    t = re.sub(r"(\d),(\d{3})(?!\d)", r"\1\2", t)  # 3,628.50 -> 3628.50

    m = DIR_RE.search(t)
    if m:
        a.direction = "BUY" if m.group(1) in BUY_WORDS else "SELL"

    sl_m = SL_RE.search(t)
    if sl_m:
        a.sl = _f(sl_m.group(1))

    tps = [(tm.group(1), _f(tm.group(2))) for tm in TP_RE.finditer(t)]
    a.tp1 = next((p for lbl, p in tps if lbl == "1"), None)
    if a.tp1 is None:
        a.tp1 = next((p for lbl, p in tps if lbl is None), None)

    # "Close partials" = fermeture partielle : impossible avec 0,01 lot, donc pas de fermeture
    a.close = bool(CLOSE_RE.search(t)) and "PARTIAL" not in t
    a.be = bool(BE_RE.search(t)) and not BE_CONDITIONNEL_RE.search(t)

    ligne = next((l for l in t.splitlines() if re.search(r"\w", l)), "")
    ligne = re.sub(r"[^\w@:.,/\-– ]", " ", ligne)
    ligne = re.sub(r"\s+", " ", ligne).strip(" .:-–,_")
    a.signal = bool(SIGNAL_RE.fullmatch(ligne)) or (
        a.sl is not None and a.tp1 is not None and bool(SIGNAL_1LIGNE_RE.fullmatch(ligne)))
    a.close_seul = a.close and len(t) <= 60 and bool(CLOSE_SEUL_RE.fullmatch(ligne))
    return a


def coherent(direction: str, sl: Optional[float], tp1: Optional[float]) -> bool:
    if sl is None or tp1 is None:
        return True
    return sl < tp1 if direction == "BUY" else sl > tp1
