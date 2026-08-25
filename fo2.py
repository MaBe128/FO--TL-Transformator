# fo2.py
from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True)
class PredX:    name: str
@dataclass(frozen=True)
class PredY:    name: str
@dataclass(frozen=True)
class EqXY:     pass
@dataclass(frozen=True)
class SucXY:    pass
@dataclass(frozen=True)
class SucYX:    pass
@dataclass(frozen=True)
class LtXY:     pass
@dataclass(frozen=True)
class LtYX:     pass
@dataclass(frozen=True)
class Neg:      sub: 'FO2Formula'
@dataclass(frozen=True)
class And:      left: 'FO2Formula'; right: 'FO2Formula'
@dataclass(frozen=True)
class Or:       left: 'FO2Formula'; right: 'FO2Formula'
@dataclass(frozen=True)
class ExistsY:  sub: 'FO2Formula'
@dataclass(frozen=True)
class ExistsX:  sub: 'FO2Formula'

FO2Formula = Union[PredX, PredY, EqXY, SucXY, SucYX, LtXY, LtYX, Neg, And, Or, ExistsY, ExistsX]