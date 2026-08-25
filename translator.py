# translator.py
from itertools import product

from fo2 import (And, EqXY, ExistsX, ExistsY, FO2Formula, LtXY, LtYX, Neg, Or,
                 PredX, PredY, SucXY, SucYX)
from tl import Ev, Next, Once, Prev, Prop, TAnd, TLFormula, TNeg, TOr

# ── TRUE / FALSE Sentinels ───────────────────────────────────────────────────

_TRUE  = Prop('__true__')
_FALSE = TNeg(Prop('__true__'))

def is_true(phi: TLFormula) -> bool:
    return phi == _TRUE

def is_false(phi: TLFormula) -> bool:
    return isinstance(phi, TNeg) and phi.sub == _TRUE


# ── Hilfsfunktionen ──────────────────────────────────────────────────────────

def make_and(formulas: list[TLFormula]) -> TLFormula:
    formulas = [f for f in formulas if not is_true(f)]
    if not formulas:                            return _TRUE
    if any(is_false(f) for f in formulas):      return _FALSE
    result = formulas[0]
    for f in formulas[1:]:
        result = TAnd(result, f)
    return result

def make_or(formulas: list[TLFormula]) -> TLFormula:
    formulas = [f for f in formulas if not is_false(f)]
    if not formulas:                            return _FALSE
    if any(is_true(f) for f in formulas):       return _TRUE
    result = formulas[0]
    for f in formulas[1:]:
        result = TOr(result, f)
    return result


def swap_vars(phi: FO2Formula) -> FO2Formula:
    """Tauscht x und y in einer FO²-Formel."""
    match phi:
        case PredX(name):   return PredY(name)
        case PredY(name):   return PredX(name)
        case EqXY():        return EqXY()
        case SucXY():       return SucYX()
        case SucYX():       return SucXY()
        case LtXY():        return LtYX()
        case LtYX():        return LtXY()
        case Neg(sub):      return Neg(swap_vars(sub))
        case And(l, r):     return And(swap_vars(l), swap_vars(r))
        case Or(l, r):      return Or(swap_vars(l), swap_vars(r))
        case ExistsY(sub):  return ExistsX(swap_vars(sub))
        case ExistsX(sub):  return ExistsY(swap_vars(sub))
        case _:             raise ValueError(f"swap_vars: unbekannte Formel {phi}")


def free_var(phi: FO2Formula) -> set[str]:
    """Gibt die freien Variablen zurück (Teilmenge von {'x','y'})."""
    match phi:
        case PredX(_):                                      return {'x'}
        case PredY(_):                                      return {'y'}
        case EqXY() | SucXY() | SucYX() | LtXY() | LtYX(): return {'x', 'y'}
        case Neg(sub):                                      return free_var(sub)
        case And(l, r) | Or(l, r):                         return free_var(l) | free_var(r)
        case ExistsY(sub):                                  return free_var(sub) - {'y'}
        case ExistsX(sub):                                  return free_var(sub) - {'x'}
        case _:                                             raise ValueError(f"free_var: {phi}")


def is_order_atom(phi: FO2Formula) -> bool:
    return isinstance(phi, (EqXY, SucXY, SucYX, LtXY, LtYX))


def qdp(phi: FO2Formula) -> int:
    match phi:
        case PredX(_) | PredY(_) | EqXY() | SucXY() | SucYX() | LtXY() | LtYX():
            return 0
        case Neg(sub):                  return qdp(sub)
        case And(l, r) | Or(l, r):     return max(qdp(l), qdp(r))
        case ExistsY(sub) | ExistsX(sub): return 1 + qdp(sub)
        case _:                         raise ValueError(f"qdp: {phi}")


# ── Vereinfachung ────────────────────────────────────────────────────────────

def flatten_or(phi: TLFormula) -> list[TLFormula]:
    if isinstance(phi, TOr):
        return flatten_or(phi.left) + flatten_or(phi.right)
    return [phi]

def flatten_and(phi: TLFormula) -> list[TLFormula]:
    if isinstance(phi, TAnd):
        return flatten_and(phi.left) + flatten_and(phi.right)
    return [phi]


def reduce_modal(parts: list[TLFormula]) -> list[TLFormula]:
    """
    Wendet modale Subsumptionsregeln an:
      X(ψ)    | F(ψ)    →  F(ψ)
      X(F(ψ)) | F(ψ)    →  F(ψ)
      X(ψ)    | X(F(ψ)) →  F(ψ)   (beide zusammen ergeben F)
      Y(ψ)    | O(ψ)    →  O(ψ)
      Y(O(ψ)) | O(ψ)    →  O(ψ)
      Y(ψ)    | Y(O(ψ)) →  O(ψ)
    """
    # ── Zukunft ──────────────────────────────────────────────────────────
    ev_subs   = {p.sub for p in parts if isinstance(p, Ev)}
    next_subs = {p.sub for p in parts if isinstance(p, Next)}
    xf_subs   = {p.sub.sub for p in parts
                 if isinstance(p, Next) and isinstance(p.sub, Ev)}

    # F(ψ) vorhanden → X(ψ) und X(F(ψ)) entfernen
    parts = [p for p in parts if not (
        (isinstance(p, Next) and p.sub in ev_subs) or
        (isinstance(p, Next) and isinstance(p.sub, Ev)
         and p.sub.sub in ev_subs)
    )]

    # X(ψ) | X(F(ψ)) ohne F(ψ) → F(ψ)
    combined_fut = next_subs & xf_subs - ev_subs
    if combined_fut:
        parts = [p for p in parts if not (
            (isinstance(p, Next) and p.sub in combined_fut) or
            (isinstance(p, Next) and isinstance(p.sub, Ev)
             and p.sub.sub in combined_fut)
        )]
        parts += [Ev(s) for s in combined_fut]

    # ── Vergangenheit ─────────────────────────────────────────────────────
    once_subs = {p.sub for p in parts if isinstance(p, Once)}
    prev_subs = {p.sub for p in parts if isinstance(p, Prev)}
    yo_subs   = {p.sub.sub for p in parts
                 if isinstance(p, Prev) and isinstance(p.sub, Once)}

    # O(ψ) vorhanden → Y(ψ) und Y(O(ψ)) entfernen
    parts = [p for p in parts if not (
        (isinstance(p, Prev) and p.sub in once_subs) or
        (isinstance(p, Prev) and isinstance(p.sub, Once)
         and p.sub.sub in once_subs)
    )]

    # Y(ψ) | Y(O(ψ)) ohne O(ψ) → O(ψ)
    combined_past = prev_subs & yo_subs - once_subs
    if combined_past:
        parts = [p for p in parts if not (
            (isinstance(p, Prev) and p.sub in combined_past) or
            (isinstance(p, Prev) and isinstance(p.sub, Once)
             and p.sub.sub in combined_past)
        )]
        parts += [Once(s) for s in combined_past]

    return parts


def negate(phi: TLFormula) -> TLFormula:
    """Liefert die 'kanonische' Negation von phi (~~ψ wird zu ψ reduziert)."""
    if isinstance(phi, TNeg):
        return phi.sub
    return TNeg(phi)


def simplify(phi: TLFormula) -> TLFormula:
    match phi:
        case Prop(_):
            return phi

        case TNeg(sub):
            s = simplify(sub)
            if is_true(s):  return _FALSE
            if is_false(s): return _TRUE
            if isinstance(s, TNeg):  return s.sub  # doppelte Negation: ~~ψ → ψ
            return TNeg(s)

        case TAnd(_, _):
            parts = [simplify(p) for p in flatten_and(phi)]
            if any(is_false(p) for p in parts):     return _FALSE
            parts = [p for p in parts if not is_true(p)]
            if not parts:                           return _TRUE
            seen = []
            for p in parts:
                if p not in seen:
                    seen.append(p)
            # Widerspruch: ψ und ~ψ gleichzeitig als Konjunkt → False
            if any(negate(p) in seen for p in seen):
                return _FALSE
            return make_and(seen)

        case TOr(_, _):
            parts = [simplify(p) for p in flatten_or(phi)]
            if any(is_true(p) for p in parts):      return _TRUE
            parts = [p for p in parts if not is_false(p)]
            if not parts:                           return _FALSE
            seen = []
            for p in parts:
                if p not in seen:
                    seen.append(p)
            parts = seen

            # Tautologie: ψ und ~ψ gleichzeitig als Disjunkt → True
            if any(negate(p) in parts for p in parts):
                return _TRUE

            # Modale Subsumption
            parts = reduce_modal(parts)

            if not parts:   return _FALSE
            return make_or(parts)

        case Next(sub):
            s = simplify(sub)
            if is_false(s): return _FALSE
            return Next(s)

        case Prev(sub):
            s = simplify(sub)
            if is_false(s): return _FALSE
            return Prev(s)

        case Ev(sub):
            s = simplify(sub)
            if is_false(s): return _FALSE
            return Ev(s)

        case Once(sub):
            s = simplify(sub)
            if is_false(s): return _FALSE
            return Once(s)

        case _:
            return phi


# ── Zerlegung von ϕ*(x,y) ───────────────────────────────────────────────────

def decompose(phi: FO2Formula) -> tuple[list, list, list, FO2Formula]:
    """
    Zerlegt ϕ*(x,y) in β(χ_i, ξ_j, ζ_k):
      χ_i : Liste von (FO2Formula, negated: bool)
      ξ_j : Teilformeln mit nur x frei (oder Satz)
      ζ_k : Teilformeln mit nur y frei
      β   : propositionale Struktur mit Platzhaltern
    """
    chi_list  = []
    xi_list   = []
    zeta_list = []

    def slot(kind: str, idx: int) -> Prop:
        return Prop(f"__slot_{kind}_{idx}__")

    def decompose_rec(phi: FO2Formula) -> FO2Formula:
        # Negiertes Ordnungsatom → χ mit negated=True
        if isinstance(phi, Neg) and is_order_atom(phi.sub):
            idx = len(chi_list)
            chi_list.append((phi.sub, True))
            return Neg(slot('chi', idx))

        # Positives Ordnungsatom → χ mit negated=False
        if is_order_atom(phi):
            idx = len(chi_list)
            chi_list.append((phi, False))
            return slot('chi', idx)

        fv = free_var(phi)

        # Nur x frei (oder Satz) → ξ
        if fv <= {'x'}:
            idx = len(xi_list)
            xi_list.append(phi)
            return slot('xi', idx)

        # Nur y frei → ζ
        if fv <= {'y'}:
            idx = len(zeta_list)
            zeta_list.append(phi)
            return slot('zeta', idx)

        # Beide Vars → rekursiv zerlegen
        match phi:
            case Neg(sub):return Neg(decompose_rec(sub))
            case And(l, r): return And(decompose_rec(l), decompose_rec(r))
            case Or(l, r):  return Or(decompose_rec(l),  decompose_rec(r))
            case _:         raise ValueError(f"decompose: {phi}")

    beta = decompose_rec(phi)
    return chi_list, xi_list, zeta_list, beta


# ── Ordnungstypen ────────────────────────────────────────────────────────────

ORDER_TYPES = ['eq', 'suc_xy', 'suc_yx', 'lt_xy_nsuc', 'lt_yx_nsuc']

def eval_chi_raw(chi: FO2Formula, tau: str) -> bool:
    match (chi, tau):
        case (EqXY(),  'eq'):                                   return True
        case (EqXY(),  _):                                      return False
        case (SucXY(), 'suc_xy'):                               return True
        case (SucXY(), _):                                      return False
        case (SucYX(), 'suc_yx'):                               return True
        case (SucYX(), _):                                      return False
        case (LtXY(),  'suc_xy') | (LtXY(),  'lt_xy_nsuc'):    return True
        case (LtXY(),  _):                                      return False
        case (LtYX(),  'suc_yx') | (LtYX(),  'lt_yx_nsuc'):    return True
        case (LtYX(),  _):                                      return False
        case _:
            raise ValueError(f"eval_chi_raw: {chi}, {tau}")


def compatible_taus(chi_list: list) -> list[str]:
    """
    Gibt nur die Ordnungstypen zurück unter denen ALLE χ_i
    gleichzeitig wahr sein können.
    """
    possible = set(ORDER_TYPES)
    for chi, negated in chi_list:
        true_under = {tau for tau in ORDER_TYPES if eval_chi_raw(chi, tau)}
        if negated:
            possible &= (set(ORDER_TYPES) - true_under)
        else:
            possible &= true_under
    return [tau for tau in ORDER_TYPES if tau in possible]


def apply_tau(tau: str, psi: TLFormula) -> TLFormula:
    match tau:
        case 'eq':          return psi
        case 'suc_xy':      return Next(psi)
        case 'suc_yx':      return Prev(psi)
        case 'lt_xy_nsuc':  return Next(Ev(psi))
        case 'lt_yx_nsuc':  return Prev(Once(psi))
        case _:             raise ValueError(f"apply_tau: {tau}")


# ── Substitution ─────────────────────────────────────────────────────────────

def substitute_beta(
    beta:     FO2Formula,
    chi_vals: list[bool],
    gamma:    list[bool],
    zeta_tl:  list[TLFormula],
) -> TLFormula:
    def subst(phi) -> TLFormula:
        match phi:
            case Prop(name) if name.startswith('__slot_chi_'):
                idx = int(name.strip('_').split('_')[-1])
                return _TRUE if chi_vals[idx] else _FALSE
            case Prop(name) if name.startswith('__slot_xi_'):
                idx = int(name.strip('_').split('_')[-1])
                return _TRUE if gamma[idx] else _FALSE
            case Prop(name) if name.startswith('__slot_zeta_'):
                idx = int(name.strip('_').split('_')[-1])
                return zeta_tl[idx]
            case Neg(sub):   return TNeg(subst(sub))
            case And(l, r):  return TAnd(subst(l), subst(r))
            case Or(l, r):   return TOr(subst(l), subst(r))
            case _:
                raise ValueError(f"substitute_beta: {phi}")
    return subst(beta)


# ── Hauptübersetzung ─────────────────────────────────────────────────────────

def translate(phi: FO2Formula) -> TLFormula:
    """
    Übersetzt FO²-Formel ϕ(x) → unary-TL.
    Theorem 1, Etessami/Vardi/Wilke 2002.
    """
    match phi:
        case PredX(name):
            return Prop(name)
        case Neg(sub):
            return simplify(TNeg(translate(sub)))
        case And(l, r):
            return simplify(TAnd(translate(l), translate(r)))
        case Or(l, r):
            return simplify(TOr(translate(l), translate(r)))
        case ExistsX(sub):
            return translate(ExistsY(swap_vars(sub)))
        case ExistsY(sub):
            return translate_exists_y(sub)
        case _:
            raise ValueError(f"translate: {phi}")




def translate_exists_y(phi_star: FO2Formula) -> TLFormula:
    chi_list, xi_list, zeta_list, beta = decompose(phi_star)

    # ── Sonderfall: ∃y. ζ(y) ohne Constraints ───────────────────────────
    # ∃y.ζ(y) heißt "ζ gilt an irgendeiner Position" — nicht nur an der
    # aktuellen! Also: ζ jetzt, ODER irgendwann in der Zukunft (F), ODER
    # irgendwann in der Vergangenheit (O).
    if not chi_list and not xi_list and len(zeta_list) == 1:
        z_tl = translate(swap_vars(zeta_list[0]))
        return simplify(make_or([z_tl, Ev(z_tl), Once(z_tl)]))

    # ── Sonderfall: ∃y. ξ(x) ohne y-Bezug ──────────────────────────────
    if not chi_list and not zeta_list:
        xi_tl = [translate(xi) for xi in xi_list]
        return simplify(make_and(xi_tl))
    
#    #wenn chi_list nur SucXY oder SucYX enthält
#    #und zeta_list leer ist, dann ist der chi-Constraint
#    #auf ω-Wörtern immer erfüllbar → chi ignorieren
#    if zeta_list == [] and all(
#        chi in (SucXY(), SucYX()) and not neg
#        for chi, neg in chi_list
#    ):
#        #
#        # → behandle als ob chi_list leer
#        chi_list = []

    # ── Normaler Fall ────────────────────────────────────────────────────
    zeta_tl = [translate(swap_vars(z)) for z in zeta_list]
    xi_tl   = [translate(xi) for xi in xi_list]
    taus    = compatible_taus(chi_list)

    if not taus:
        return _FALSE

    outer_disjuncts = []

    for gamma in product([True, False], repeat=len(xi_list)):
        if xi_tl:
            guards = [
                xi_tl[j] if gamma[j] else TNeg(xi_tl[j])
                for j in range(len(xi_list))
            ]
            guard = simplify(make_and(guards))
            if is_false(guard):
                continue
        else:
            guard = None

        tau_disjuncts  = []
        guard_consumed = False

        for tau in taus:
            # Rohwert ohne Negation – Negation steckt bereits in beta
            chi_vals = [eval_chi_raw(chi, tau) for chi, _ in chi_list]
            inner    = substitute_beta(beta, chi_vals, list(gamma), zeta_tl)
            inner    = simplify(inner)

            if not is_false(inner):
                if is_true(inner) and guard is not None and tau != 'eq':
                    tau_disjuncts.append(apply_tau(tau, guard))
                    guard_consumed = True
                else:
                    tau_disjuncts.append(apply_tau(tau, inner))

        if not tau_disjuncts:
            continue

        tau_part = simplify(make_or(tau_disjuncts))

        if guard is not None and not guard_consumed:
            outer_disjuncts.append(simplify(TAnd(guard, tau_part)))
        else:
            outer_disjuncts.append(tau_part)

    if not outer_disjuncts:
        return _FALSE

    return simplify(make_or(outer_disjuncts))