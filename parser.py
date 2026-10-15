# parser.py
from lark import Lark, Transformer

from fo2 import (And, EqXY, ExistsX, ExistsY, FO2Formula, LtXY, LtYX, Neg, Or,
                 PredX, PredY, SucXY, SucYX)

GRAMMAR = r"""
    ?formula   : iff_expr

    ?iff_expr  : impl_expr ("<->" impl_expr)*   -> chain_iff
    ?impl_expr : or_expr ("->" or_expr)*        -> chain_implies
    ?or_expr   : and_expr ("|" and_expr)*       -> chain_or
    ?and_expr  : not_expr ("&" not_expr)*       -> chain_and
    ?not_expr  : "~" not_expr                   -> neg
               | "EY" not_expr                  -> exists_y
               | "EX" not_expr                  -> exists_x
               | atom
               | "(" formula ")"

    ?atom : "Px" NAME -> pred_x
          | "Py" NAME -> pred_y
          | "x=y" -> eq_xy
          | "suc(x,y)" -> suc_xy
          | "suc(y,x)" -> suc_yx
          | "x<y" -> lt_xy
          | "y<x" -> lt_yx

    NAME : /[a-z][a-z0-9]*/
    %ignore " "
"""

class FO2Transformer(Transformer):
    def neg(self, args): return Neg(args[0])

    def chain_and(self, args):
        r = args[0]
        for a in args[1:]:
            r = And(r, a)
        return r

    def chain_or(self, args):
        r = args[0]
        for a in args[1:]:
            r = Or(r, a)
        return r

    def chain_implies(self, args):
        # rechtsassoziativ: A -> B -> C  ==  A -> (B -> C)
        r = args[-1]
        for a in reversed(args[:-1]):
            r = Or(Neg(a), r)
        return r

    def chain_iff(self, args):
        r = args[0]
        for a in args[1:]:
            r = Or(And(r, a), And(Neg(r), Neg(a)))
        return r

    def exists_y(self, args): return ExistsY(args[0])
    def exists_x(self, args): return ExistsX(args[0])
    def pred_x(self, args): return PredX(str(args[0]))
    def pred_y(self, args): return PredY(str(args[0]))
    def eq_xy(self, _): return EqXY()
    def suc_xy(self, _): return SucXY()
    def suc_yx(self, _): return SucYX()
    def lt_xy(self, _): return LtXY()
    def lt_yx(self, _): return LtYX()

parser = Lark(GRAMMAR, start='formula', parser='lalr')

def parse_fo2(text: str) -> FO2Formula:
    tree = parser.parse(text)
    return FO2Transformer().transform(tree)