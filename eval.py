# eval.py
from fo2 import (And, EqXY, ExistsX, ExistsY, FO2Formula, LtXY, LtYX, Neg, Or,
                 PredX, PredY, SucXY, SucYX)
from tl import Ev, Next, Once, Prev, Prop, TAnd, TLFormula, TNeg, TOr

Word = list[frozenset]


# ── FO² Evaluator ────────────────────────────────────────────────────────────

def eval_fo2(phi: FO2Formula, word: Word, x: int = None, y: int = None) -> bool:
    n = len(word)

    match phi:
        # ── Atomare Ordnungsformeln ───────────────────────────────────────
        case EqXY():
            return x == y
        case SucXY():
            return y == x + 1
        case SucYX():
            return x == y + 1
        case LtXY():
            return x < y
        case LtYX():
            return y < x

        # ── Atomare Prädikate ─────────────────────────────────────────────
        case PredX(name):
            return 0 <= x < n and name in word[x]
        case PredY(name):
            return 0 <= y < n and name in word[y]

        # ── Boolesche Konnektive ──────────────────────────────────────────
        case Neg(sub):
            return not eval_fo2(sub, word, x, y)
        case And(left, right):
            return eval_fo2(left, word, x, y) and eval_fo2(right, word, x, y)
        case Or(left, right):
            return eval_fo2(left, word, x, y) or eval_fo2(right, word, x, y)

        # ── Quantoren ────────────────────────────────────────────────────
        case ExistsY(sub):
            return any(eval_fo2(sub, word, x, j) for j in range(n))
        case ExistsX(sub):
            return any(eval_fo2(sub, word, i, y) for i in range(n))

        case _:
            raise ValueError(f"Unbekannte FO²-Formel: {phi}")


def eval_fo2_sentence(phi: FO2Formula, word: Word) -> bool:
    """Wertet einen FO²-Satz (keine freien Variablen) aus."""
    return eval_fo2(phi, word, x=0, y=0)


def eval_fo2_at(phi: FO2Formula, word: Word, i: int) -> bool:
    """Wertet ϕ(x) mit freier Variable x an Position i aus."""
    return eval_fo2(phi, word, x=i, y=0)


# ── unary-TL Evaluator ───────────────────────────────────────────────────────

def eval_tl(phi: TLFormula, word: Word, i: int) -> bool:
    n = len(word)

    match phi:
        # ── Atomare Proposition ───────────────────────────────────────────
        case Prop(name):
            # Sentinels für TRUE/FALSE
            if name == '__true__':  return True
            return 0 <= i < n and name in word[i]

        # ── Boolesche Konnektive ──────────────────────────────────────────
        case TNeg(sub):
            return not eval_tl(sub, word, i)
        case TAnd(left, right):
            return eval_tl(left, word, i) and eval_tl(right, word, i)
        case TOr(left, right):
            return eval_tl(left, word, i) or eval_tl(right, word, i)

        # ── Temporale Operatoren ──────────────────────────────────────────
        case Next(sub):
            # X(ψ): ψ gilt an der nächsten Position
            return i + 1 < n and eval_tl(sub, word, i + 1)

        case Prev(sub):
            # Y(ψ): ψ gilt an der vorherigen Position
            return i - 1 >= 0 and eval_tl(sub, word, i - 1)

        case Ev(sub):
            # F(ψ): ψ gilt irgendwann strikt in der Zukunft (j > i)
            return any(eval_tl(sub, word, j) for j in range(i + 1, n))

        case Once(sub):
            # O(ψ): ψ galt irgendwann strikt in der Vergangenheit (j < i)
            return any(eval_tl(sub, word, j) for j in range(0, i))

        case _:
            raise ValueError(f"Unbekannte TL-Formel: {phi}")


def eval_tl_sentence(phi: TLFormula, word: Word) -> bool:
    """Wertet einen TL-Satz aus: Auswertung an Position 0."""
    return eval_tl(phi, word, 0)