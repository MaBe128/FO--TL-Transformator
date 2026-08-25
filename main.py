# main.py
import sys
# Erhöht das Limit drastisch für die Untersuchung des exponentiellen Blowups
sys.setrecursionlimit(100000) 

import time
import os
import re
from parser import parse_fo2

from tl import Ev, Next, Once, Prev, Prop, TAnd, TLFormula, TNeg, TOr
from translator import qdp, translate


def pretty_tl(phi: TLFormula) -> str:
    """Gibt eine lesbare TL-Formel ohne unnötige Klammern aus."""
    def needs_parens_and(child: TLFormula) -> bool:
        return isinstance(child, TOr)

    def needs_parens_modal(child: TLFormula) -> bool:
        return isinstance(child, (TAnd, TOr))

    match phi:
        case Prop(name):
            if name == '__true__':  return '⊤'
            if name.startswith('__'):  return '⊥'
            return name

        case TNeg(sub):
            s = pretty_tl(sub)
            if isinstance(sub, (TAnd, TOr, TNeg)): return f'~({s})'
            return f'~{s}'

        case TAnd(l, r):
            sl = pretty_tl(l)
            sr = pretty_tl(r)
            if needs_parens_and(l):  sl = f'({sl})'
            if needs_parens_and(r):  sr = f'({sr})'
            return f'{sl} & {sr}'

        case TOr(l, r):
            sl = pretty_tl(l)
            sr = pretty_tl(r)
            return f'{sl} | {sr}'

        case Next(sub):
            s = pretty_tl(sub)
            if needs_parens_modal(sub): return f'X({s})'
            return f'X{s}'

        case Prev(sub):
            s = pretty_tl(sub)
            if needs_parens_modal(sub): return f'Y({s})'
            return f'Y{s}'

        case Ev(sub):
            s = pretty_tl(sub)
            if needs_parens_modal(sub): return f'F({s})'
            return f'F{s}'

        case Once(sub):
            s = pretty_tl(sub)
            if needs_parens_modal(sub): return f'O({s})'
            return f'O{s}'

        case _:
            return str(phi)


def wrap_formula(text: str, width: int = 100) -> str:
    """
    Bricht eine lange logische Zeile in einen sauberen Blocksatz um.
    Trennt bevorzugt nach Operatoren (&, |), um die Struktur zu wahren.
    """
    # Regex sucht nach Trennpunkten nach logischen Operatoren oder Klammern
    pattern = re.compile(r'(&|\||\)\s*)\s*')
    lines = []
    current_line = []
    current_length = 0

    # Text anhand von logischen Einheiten splitten
    tokens = pattern.split(text)
    
    for token in tokens:
        if not token:
            continue
        # Wenn die Zeile zu lang wird, fügen wir einen Umbruch ein
        if current_length + len(token) > width and current_line:
            lines.append("".join(current_line).rstrip())
            current_line = []
            current_length = 0
        
        current_line.append(token)
        current_length += len(token)
        
    if current_line:
        lines.append("".join(current_line).rstrip())
        
    return "\n".join(lines)


def main():
    print("FO² → unary-TL Translator")
    print("Syntax: ~  &  |  EY  EX  Px<name>  Py<name>  x=y  x<y  y<x  suc(x,y)  suc(y,x)")
    print("Beenden mit 'exit' oder Strg+C\n")

    while True:
        try:
            raw = input("FO²> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nTschüss!")
            sys.exit(0)

        if not raw:
            continue
        if raw.lower() == 'exit':
            print("Tschüss!")
            sys.exit(0)

        try:
            fo2 = parse_fo2(raw)
            
            # Zeitmessung starten
            start_time = time.perf_counter()
            
            tl = translate(fo2)
            qt = qdp(fo2)
            tl_string = pretty_tl(tl)
            
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000

            # Formatierung in strukturierten Blocksatz
            formatted_formula = wrap_formula(tl_string, width=120)

            # Datei schreiben
            with open("Ausgabe.txt", "w", encoding="utf-8") as f:
                f.write(f"==================================================\n")
                f.write(f"METADATEN DER TRANSFORMATION\n")
                f.write(f"==================================================\n")
                f.write(f"Quantorentiefe (qdp): {qt}\n")
                f.write(f"Berechnungszeit:      {duration_ms:.4f} ms\n")
                f.write(f"Formellaenge:         {len(tl_string)} Zeichen\n")
                f.write(f"==================================================\n\n")
                f.write(f"{formatted_formula}\n")

            file_size_kb = os.path.getsize("Ausgabe.txt") / 1024

            #Konsolen Ausgabe
            print(f"Quantorentiefe:  {qt}")
            print(f"Berechnungszeit: {duration_ms:.4f} ms")
            print(f"Formellänge:     {len(tl_string)} Zeichen")
            print(f"Ausgabe strukturiert exportiert nach 'Ausgabe.txt' ({file_size_kb:.2f} KB)\n")
            
        except Exception as e:
            print(f"Fehler: {e}\n")


if __name__ == "__main__":
    main()
