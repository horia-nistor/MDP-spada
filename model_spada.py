"""
model_spada.py
==============
Implementarea modelelor din Capitolul 3 al lucrarii de licenta
"Procese Decizionale Markov si aplicatii in scrima" (Nistor Horia-Costa).

Continut:
  * estimeaza_parametri  -- estimarea prin verosimilitate maxima (Sectiunea 3.5.1, Tabelul 3.1);
  * v_tie                -- probabilitatea de castig la 14-14 (Teorema 3.3.1);
  * v_tie_prio           -- minutul suplimentar cu prioritate trasa la sorti (ecuatia 3.1);
  * solve_basic          -- Algoritmul 5: formularea de baza (SSO-MDP fara timp);
  * solve_budget         -- Algoritmul 6: inductie inapoi pentru modelul cu buget de faze.

Conventii de notatie (vezi Anexa A):
  starea regulamentara = scorul (x, y);  x = tusele lui P,  y = tusele lui Q.
  o actiune a are patru rezultate: score (tusa simpla P), receive (tusa simpla Q),
  double (tusa dubla), null (nicio tusa), cu p_score + p_receive + p_double + p_null = 1.
"""

from __future__ import annotations
import csv
from collections import defaultdict

WIN = 15  # numarul de tuse necesar pentru victorie

ACTIUNI = ("riscant", "sigur")
REZULTATE = ("tusa_P", "tusa_Q", "dubla", "nimic")

# corespondenta rezultat (din CSV) -> cheia probabilitatii folosita in cod
_CHEI = {
    "tusa_P": "score",
    "tusa_Q": "receive",
    "dubla": "double",
    "nimic": "null",
}


# --------------------------------------------------------------------------- #
#  Estimarea parametrilor (Sectiunea 3.5.1)
# --------------------------------------------------------------------------- #
def estimeaza_parametri(cale_csv: str) -> dict:
    """Estimeaza p^score, p^receive, p^double, p^null pentru fiecare actiune
    prin verosimilitate maxima, conform Sectiunii 3.5.1. Reproduce Tabelul 3.1."""
    contor = {a: defaultdict(int) for a in ACTIUNI}
    total = defaultdict(int)
    with open(cale_csv, newline="", encoding="utf-8") as f:
        for rand in csv.DictReader(f):
            a = rand["actiune"].strip()
            r = rand["rezultat"].strip()
            contor[a][_CHEI[r]] += 1
            total[a] += 1
    params = {}
    for a in ACTIUNI:
        n = total[a]
        if n == 0:
            raise ValueError(f"Nicio faza inregistrata pentru actiunea '{a}'.")
        params[a] = {cheie: contor[a][cheie] / n for cheie in
                     ("score", "receive", "double", "null")}
    return params


# --------------------------------------------------------------------------- #
#  Finalul de egalitate (Teorema 3.3.1 si ecuatia 3.1)
# --------------------------------------------------------------------------- #
def v_tie(params: dict, a: str) -> float:
    """Teorema 3.3.1: probabilitatea de castig la 14-14 jucand stationar actiunea a.
    v^tie_a = alpha_a / (alpha_a + beta_a), cu alpha_a = p^score, beta_a = p^receive."""
    alpha = params[a]["score"]
    beta = params[a]["receive"]
    return alpha / (alpha + beta)


def v_tie_prio(params: dict, q: float) -> float:
    """Ecuatia (3.1): probabilitatea de castig in minutul suplimentar cu prioritate
    trasa la sorti. P joaca actiunea care maximizeaza raportul tusei simple decisive:
        v^tie_prio = (1 - q) * max_a [alpha_a / (alpha_a + beta_a)] + q / 2."""
    raport = max(v_tie(params, a) for a in ACTIUNI)
    return (1 - q) * raport + q / 2


# --------------------------------------------------------------------------- #
#  Utilitar
# --------------------------------------------------------------------------- #
def _stare_terminala(x: int, y: int):
    """Valoarea unei stari terminale, sau None daca starea nu e terminala."""
    if x >= WIN:
        return 1.0   # P a atins 15 tuse -> victorie
    if y >= WIN:
        return 0.0   # Q a atins 15 tuse -> infrangere
    return None


# --------------------------------------------------------------------------- #
#  Algoritmul 5: rezolvarea formularii de baza
# --------------------------------------------------------------------------- #
def solve_basic(params: dict):
    """Algoritmul 5. Returneaza (v, politica), dictionare indexate dupa (x, y).
    Structura este aciclica in sigma = x + y; auto-buclele (null si tusa dubla
    anulata la 14-14) sunt agregate analitic (probabilitati conditionate, resp.
    formula din Teorema 3.3.1)."""
    v, politica = {}, {}

    # stari terminale
    for x in range(WIN + 1):
        for y in range(WIN + 1):
            if (x, y) == (WIN, WIN):
                continue
            t = _stare_terminala(x, y)
            if t is not None:
                v[(x, y)] = t

    # starea de egalitate 14-14 (Teorema 3.3.1)
    val_tie = {a: v_tie(params, a) for a in ACTIUNI}
    a_opt = max(ACTIUNI, key=lambda a: val_tie[a])
    v[(14, 14)] = val_tie[a_opt]
    politica[(14, 14)] = a_opt

    # restul starilor, in ordine descrescatoare a sumei sigma = x + y (de la 27 la 0)
    for sigma in range(2 * WIN - 3, -1, -1):
        for x in range(WIN):
            y = sigma - x
            if y < 0 or y >= WIN or (x, y) == (14, 14):
                continue
            cel_mai_bun, act = -1.0, None
            for a in ACTIUNI:
                p = params[a]
                den = 1.0 - p["null"]            # conditionare pe producerea unei tuse
                ps, pr, pd = p["score"] / den, p["receive"] / den, p["double"] / den
                val = (ps * v[(x + 1, y)]
                       + pr * v[(x, y + 1)]
                       + pd * v[(x + 1, y + 1)])
                if val > cel_mai_bun:
                    cel_mai_bun, act = val, a
            v[(x, y)] = cel_mai_bun
            politica[(x, y)] = act
    return v, politica


# --------------------------------------------------------------------------- #
#  Algoritmul 6: inductie inapoi pentru modelul cu buget de faze
# --------------------------------------------------------------------------- #
def solve_budget(params: dict, tau_max: int, q: float):
    """Algoritmul 6. Returneaza (v, politica), indexate dupa (x, y, tau).
    Modelul nu mai renormalizeaza null-ul: fiecare faza consuma o unitate de buget."""
    v, politica = {}, {}
    vtp = v_tie_prio(params, q)

    # frontiera la tau = 0: asaltul se decide dupa scorul curent (egalitatea -> minut suplimentar)
    for x in range(WIN + 1):
        for y in range(WIN + 1):
            if (x, y) == (WIN, WIN):
                continue
            t = _stare_terminala(x, y)
            if t is not None:
                v[(x, y, 0)] = t
            elif x > y:
                v[(x, y, 0)] = 1.0
            elif x < y:
                v[(x, y, 0)] = 0.0
            else:                                 # x == y
                v[(x, y, 0)] = vtp

    # stari terminale absorbante: valoarea nu depinde de tau
    for tau in range(1, tau_max + 1):
        for x in range(WIN + 1):
            for y in range(WIN + 1):
                if (x, y) == (WIN, WIN):
                    continue
                t = _stare_terminala(x, y)
                if t is not None:
                    v[(x, y, tau)] = t

    # inductie inapoi pe tau
    for tau in range(1, tau_max + 1):
        for x in range(WIN):
            for y in range(WIN):
                cel_mai_bun, act = -1.0, None
                for a in ACTIUNI:
                    p = params[a]
                    if (x, y) == (14, 14):        # tusa dubla anulata
                        val = (p["score"] * v[(15, 14, tau - 1)]
                               + p["receive"] * v[(14, 15, tau - 1)]
                               + (p["double"] + p["null"]) * v[(14, 14, tau - 1)])
                    else:
                        val = (p["score"] * v[(x + 1, y, tau - 1)]
                               + p["receive"] * v[(x, y + 1, tau - 1)]
                               + p["double"] * v[(x + 1, y + 1, tau - 1)]
                               + p["null"] * v[(x, y, tau - 1)])
                    if val > cel_mai_bun:
                        cel_mai_bun, act = val, a
                v[(x, y, tau)] = cel_mai_bun
                politica[(x, y, tau)] = act
    return v, politica


# --------------------------------------------------------------------------- #
#  Punct de intrare: reproduce rezultatele numerice din Sectiunea 3.5
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    params = estimeaza_parametri("date_meci.csv")

    print("Parametri estimati (Tabelul 3.1):")
    for a in ACTIUNI:
        p = params[a]
        print(f"  {a:8s}: p_score={p['score']:.3f}  p_receive={p['receive']:.3f}  "
              f"p_double={p['double']:.3f}  p_null={p['null']:.3f}")

    v_b, _ = solve_basic(params)
    print(f"\nFormularea de baza:   v(0,0)      = {v_b[(0, 0)]:.2f}")

    TAU_MAX, Q = 21, 0.10
    v_t, _ = solve_budget(params, TAU_MAX, Q)
    print(f"Model cu buget:       v(0,0,{TAU_MAX})  = {v_t[(0, 0, TAU_MAX)]:.2f}   (q = {Q})")
