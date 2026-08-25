# parser.py
from lark import Lark, Transformer

from fo2 import (And, EqXY, ExistsX, ExistsY, FO2Formula, LtXY, LtYX, Neg, Or,
                 PredX, PredY, SucXY, SucYX)

GRAMMAR = r"""
    ?formula : "~" formula           -> neg
             | formula "&" formula   -> and_
             | formula "|" formula   -> or_
             | formula "->" formula  -> implies
             | formula "<->" formula -> iff
             | "EY" formula          -> exists_y
             | "EX" formula          -> exists_x
             | atom
             | "(" formula ")"

    ?atom : "Px" NAME  -> pred_x
          | "Py" NAME  -> pred_y
          | "x=y"      -> eq_xy
          | "suc(x,y)" -> suc_xy
          | "suc(y,x)" -> suc_yx
          | "x<y"      -> lt_xy
          | "y<x"      -> lt_yx

    NAME : /[a-z][a-z0-9]*/
    %ignore " "
"""

class FO2Transformer(Transformer):
    def neg(self, args):      return Neg(args[0])
    def and_(self, args):     return And(args[0], args[1])
    def or_(self, args):      return Or(args[0], args[1])
    def exists_y(self, args): return ExistsY(args[0])
    def exists_x(self, args): return ExistsX(args[0])
    def implies(self, args):
        # A -> B  ≡  ~A | B
        return Or(Neg(args[0]), args[1])
    def iff(self, args):
        # A <-> B  ≡  (A & B) | (~A & ~B)
        a, b = args[0], args[1]
        return Or(And(a, b), And(Neg(a), Neg(b)))
    def pred_x(self, args):   return PredX(str(args[0]))
    def pred_y(self, args):   return PredY(str(args[0]))
    def eq_xy(self, _):       return EqXY()
    def suc_xy(self, _):      return SucXY()
    def suc_yx(self, _):      return SucYX()
    def lt_xy(self, _):       return LtXY()
    def lt_yx(self, _):       return LtYX()


parser = Lark(GRAMMAR, start='formula', ambiguity='resolve')

def parse_fo2(text: str) -> FO2Formula:
    tree = parser.parse(text)
    return FO2Transformer().transform(tree)