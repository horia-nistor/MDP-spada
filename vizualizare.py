"""
vizualizare.py
==============
Genereaza Figurile 3.1-3.4 din Capitolul 3 al lucrarii
"Procese Decizionale Markov si aplicatii in scrima" (Nistor Horia-Costa).

  * Figura 3.1 -- politica optima a SSO-MDP-ului de baza, cu traiectoria reala;
  * Figura 3.2 -- harta probabilitatii de castig v(x, y) (formularea de baza);
  * Figura 3.3 -- politica optima a modelului cu buget la tau = tau_max;
  * Figura 3.4 -- convergenta v(0,0,tau_max) catre valoarea formularii de baza.

In Figurile 3.1 si 3.3, cerculetele traiectoriei sunt colorate dupa actiunea
efectiv jucata de P in starea respectiva (rosu = riscant, albastru = sigur),
ca sa se poata compara direct cu actiunea optima indicata de fundal.

Rulare:  python3 vizualizare.py
Produce fisierele figura_3_1.png ... figura_3_4.png in directorul curent.
"""

from __future__ import annotations
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

import model_spada as m

# --- parametri ai studiului de caz (Sectiunea 3.5) ---
CALE_DATE = "date_meci.csv"
TAU_MAX = 21
Q = 0.10
SCOR_FINAL = (15, 10)        # Cannone 15 - Siklosi 10

# --- culori ---
ROSU = "#c0392b"      # joc riscant
ALBASTRU = "#2c6fbb"  # joc sigur
AURIU = "#f1c40f"     # scorul final


def _culoare_actiune(a):
    return ROSU if a == "riscant" else ALBASTRU


# --------------------------------------------------------------------------- #
#  Traiectoria reala: punctele scorului si actiunea jucata in fiecare faza
# --------------------------------------------------------------------------- #
def traiectoria(cale_csv):
    """Returneaza (puncte, actiuni):
      puncte[i]   = scorul (x, y) dupa faza i (puncte[0] = (0, 0));
      actiuni[i]  = actiunea jucata in faza i+1, adica DIN starea puncte[i]."""
    x, y = 0, 0
    puncte = [(0, 0)]
    actiuni = []
    with open(cale_csv, newline="", encoding="utf-8") as f:
        for rand in csv.DictReader(f):
            actiuni.append(rand["actiune"].strip())
            r = rand["rezultat"].strip()
            if r == "tusa_P":
                x += 1
            elif r == "tusa_Q":
                y += 1
            elif r == "dubla":
                x += 1
                y += 1
            # "nimic" nu schimba scorul
            puncte.append((x, y))
    return puncte, actiuni


# --------------------------------------------------------------------------- #
#  Harta de politica (Figurile 3.1 si 3.3)
# --------------------------------------------------------------------------- #
def _harta_politica(politica, get_actiune, titlu, nume_fisier, drum):
    puncte, actiuni = drum

    grila = [[0] * m.WIN for _ in range(m.WIN)]       # grila[y][x]
    for x in range(m.WIN):
        for y in range(m.WIN):
            grila[y][x] = 0 if get_actiune(politica, x, y) == "riscant" else 1

    fig, ax = plt.subplots(figsize=(7, 6))
    
    ax.imshow(grila, origin="lower", cmap=ListedColormap([ROSU, ALBASTRU]),
              extent=(-0.5, m.WIN - 0.5, -0.5, m.WIN - 0.5), aspect="equal")

    ax.plot([-0.5, m.WIN + 0.5], [-0.5, m.WIN + 0.5],
            "k--", linewidth=1, alpha=0.7)            # diagonala x = y

    ax.set_xlim(-0.5, m.WIN + 0.5)
    ax.set_ylim(-0.5, m.WIN + 0.5)

    # linia traiectoriei
    xs, ys = zip(*puncte)
    ax.plot(xs, ys, "-", color="white", linewidth=1.5, zorder=3)

    # cerculetele, colorate dupa actiunea lui P in starea respectiva
    for (px, py), a in zip(puncte, actiuni):
        ax.plot(px, py, "o", color=_culoare_actiune(a),
                markeredgecolor="white", markeredgewidth=1.4,
                markersize=7, zorder=4)

    ax.plot(*SCOR_FINAL, marker="*", color=AURIU, markeredgecolor="black",
            markersize=22, zorder=5)

    ax.set_xlabel("Scorul lui $P$ ($x$)")
    ax.set_ylabel("Scorul lui $Q$ ($y$)")
    ax.set_title(titlu)
    ax.set_xticks(range(0, m.WIN + 1, 2))
    ax.set_yticks(range(0, m.WIN + 1, 2))

    legenda = [
        Patch(facecolor=ROSU, label="joc riscant (optim)"),
        Patch(facecolor=ALBASTRU, label="joc sigur (optim)"),
        Line2D([0], [0], marker="o", color=ROSU, markeredgecolor="white",
               markeredgewidth=1.4, linestyle="None", label="$P$ a jucat riscant"),
        Line2D([0], [0], marker="o", color=ALBASTRU, markeredgecolor="white",
               markeredgewidth=1.4, linestyle="None", label="$P$ a jucat sigur"),
        Line2D([0], [0], marker="*", color=AURIU, markeredgecolor="black",
               linestyle="None", markersize=14, label="scor final (15-10)"),
    ]
    ax.legend(handles=legenda, loc="lower right", fontsize=8, framealpha=0.95)

    fig.tight_layout()
    fig.savefig(nume_fisier, dpi=200, bbox_inches="tight")
    plt.close(fig)


def figura_3_1(params, drum):
    _, politica = m.solve_basic(params)
    _harta_politica(
        politica, lambda pol, x, y: pol[(x, y)],
        "Politica optimă a SSO-MDP-ului de bază",
        "figura_3_1.png", drum)


def figura_3_3(params, drum):
    _, politica = m.solve_budget(params, TAU_MAX, Q)
    _harta_politica(
        politica, lambda pol, x, y: pol[(x, y, TAU_MAX)],
        r"Politica optimă la începutul asaltului ($\tau = \tau_{\max}$)",
        "figura_3_3.png", drum)


# --------------------------------------------------------------------------- #
#  Harta probabilitatii de castig (Figura 3.2)
# --------------------------------------------------------------------------- #
def figura_3_2(params):
    v, _ = m.solve_basic(params)
    grila = [[v[(x, y)] for x in range(m.WIN)] for y in range(m.WIN)]

    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(grila, origin="lower", cmap="RdYlGn", vmin=0, vmax=1,
                   extent=(-0.5, m.WIN - 0.5, -0.5, m.WIN - 0.5), aspect="equal")
    ax.plot([-0.5, m.WIN - 0.5], [-0.5, m.WIN - 0.5], "k--", linewidth=1, alpha=0.7)

    ax.set_xlabel("Scorul lui $P$ ($x$)")
    ax.set_ylabel("Scorul lui $Q$ ($y$)")
    ax.set_title(r"Probabilitatea de câștig $v(x, y)$ a lui Cannone")
    ax.set_xticks(range(0, m.WIN + 1, 2))
    ax.set_yticks(range(0, m.WIN + 1, 2))

    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label("Probabilitatea de câștig")

    fig.tight_layout()
    fig.savefig("figura_3_2.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
#  Convergenta in functie de bugetul de faze (Figura 3.4)
# --------------------------------------------------------------------------- #
def figura_3_4(params, tau_lim=45):
    valoare_baza = m.solve_basic(params)[0][(0, 0)]
    v, _ = m.solve_budget(params, tau_lim, Q)
    taus = list(range(1, tau_lim + 1))
    valori = [v[(0, 0, t)] for t in taus]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(taus, valori, "-", color=ALBASTRU, linewidth=2)
    ax.axhline(valoare_baza, color="black", linestyle="--", linewidth=1)
    ax.annotate(f"valoarea formulării de bază ({valoare_baza:.2f})",
                xy=(tau_lim, valoare_baza),
                xytext=(tau_lim * 0.45, valoare_baza + 0.012), fontsize=9)

    v21 = v[(0, 0, TAU_MAX)]
    ax.plot(TAU_MAX, v21, "o", color=ROSU, markersize=8, zorder=5)
    ax.annotate(rf"$\tau_{{\max}} = {TAU_MAX}$ (acest meci)",
                xy=(TAU_MAX, v21), xytext=(TAU_MAX + 2, v21 - 0.05),
                fontsize=9, color=ROSU,
                arrowprops=dict(arrowstyle="->", color=ROSU))

    ax.set_xlabel(r"$\tau_{\max}$ (numărul maxim de faze de arme)")
    ax.set_ylabel(r"$v(0, 0, \tau_{\max})$")
    ax.set_title(r"Convergența modelului cu buget la SSO-MDP-ul de bază")
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig("figura_3_4.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    params = m.estimeaza_parametri(CALE_DATE)
    drum = traiectoria(CALE_DATE)

    figura_3_1(params, drum)
    figura_3_2(params)
    figura_3_3(params, drum)
    figura_3_4(params)
    print("Figurile 3.1-3.4 au fost generate (figura_3_1.png ... figura_3_4.png).")
