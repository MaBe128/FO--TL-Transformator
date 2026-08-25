# tl.py
from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True)
class Prop:     name: str
@dataclass(frozen=True)
class TNeg:     sub: 'TLFormula'
@dataclass(frozen=True)
class TAnd:     left: 'TLFormula'; right: 'TLFormula'
@dataclass(frozen=True)
class TOr:      left: 'TLFormula'; right: 'TLFormula'
@dataclass(frozen=True)
class Next:     sub: 'TLFormula'
@dataclass(frozen=True)
class Prev:     sub: 'TLFormula'
@dataclass(frozen=True)
class Ev:       sub: 'TLFormula'
@dataclass(frozen=True)
class Once:     sub: 'TLFormula'

TLFormula = Union[Prop, TNeg, TAnd, TOr, Next, Prev, Ev, Once]