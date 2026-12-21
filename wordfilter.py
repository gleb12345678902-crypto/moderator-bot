"""Нормализация текста и поиск запрещённых фрагментов (по сочетанию букв)."""
import re
import unicodedata

# похожие символы -> кириллица, цифры -> буквы
LOOK = {
    "a": "а", "e": "е", "o": "о", "p": "р", "c": "с", "y": "у", "x": "х",
    "k": "к", "h": "н", "b": "в", "m": "м", "t": "т", "n": "п",
    "0": "о", "3": "з", "4": "ч", "6": "б", "9": "д",
}
_REP = re.compile(r"(.)\1+")
BIG_GAP = 10 ** 6


def normalize(text: str, gap: int = 10) -> str:
    """Нижний регистр, ё=е, й=и, замена похожих символов, удаление всего,
    что не буква, схлопывание повторов. Если между буквами больше gap
    посторонних символов, ставится разделитель '|' (склейка запрещена)."""
    text = unicodedata.normalize("NFKD", text.lower())
    out = []
    run = 0
    for ch in text:
        if unicodedata.category(ch) in ("Mn", "Me", "Cf"):
            continue
        ch = LOOK.get(ch, ch)
        if ch.isalpha():
            if out and run > gap:
                out.append("|")
            out.append(ch)
            run = 0
        else:
            run += 1
    return _REP.sub(r"\1", "".join(out))


def _find_all(hay: str, needle: str):
    i = hay.find(needle)
    while i != -1:
        yield i
        i = hay.find(needle, i + 1)


class Matcher:
    def __init__(self):
        self.bl = []  # [(norm, raw)]
        self.wl = []

    def load(self, bl_rows, wl_rows):
        self.bl = [(r["norm"], r["raw"]) for r in bl_rows]
        self.wl = [(r["norm"], r["raw"]) for r in wl_rows]

    def scan(self, text: str, gap: int = 10):
        t = normalize(text, gap)
        hits, spans = [], []
        if not t:
            return t, hits, spans
        for n, raw in self.bl:
            if len(n) <= len(t):
                for i in _find_all(t, n):
                    hits.append((i, i + len(n), raw))
        if hits:
            for n, raw in self.wl:
                if len(n) <= len(t):
                    for i in _find_all(t, n):
                        spans.append((i, i + len(n), raw))
        return t, hits, spans

    def check(self, text: str, gap: int = 10):
        """Вернуть запрещённую запись или None. БС проверяется только
        при совпадении с ЧС и спасает совпадение, лежащее внутри него."""
        _, hits, spans = self.scan(text, gap)
        for s, e, raw in hits:
            if not any(ws <= s and e <= we for ws, we, _ in spans):
                return raw
        return None
