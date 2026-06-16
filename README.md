# Procese Decizionale Markov și aplicații în scrimă — cod sursă

Cod sursă și date pentru lucrarea de licență *„Procese Decizionale Markov și
aplicații în scrimă"* (Nistor Horia-Costa, Facultatea de Matematică și
Informatică, Universitatea din București, 2026).

Implementează modelele din Capitolul 3 și generează Figurile 3.1–3.4.

## Fișiere

| Fișier | Conținut |
|---|---|
| `model_spada.py` | Algoritmii 5 și 6: estimarea parametrilor, finalul de egalitate (Teorema 3.3.1 + ec. 3.1), formularea de bază și modelul cu buget de faze. |
| `vizualizare.py` | Generarea Figurilor 3.1–3.4. |
| `date_meci.csv` | Cele 21 de faze de arme colectate din finala Cannone–Siklósi (Tokyo 2020). |

## Cerințe

- Python 3.9+
- `matplotlib` (doar pentru `vizualizare.py`)

```bash
pip install matplotlib
```

## Rulare

```bash
python3 model_spada.py     # afișează Tabelul 3.1 și valorile v(0,0) = 0.95 și v(0,0,21) = 0.94
python3 vizualizare.py     # generează figura_3_1.pdf ... figura_3_4.pdf
```

## Note

- Parametrii studiului de caz: `tau_max = 21`, `q = 0.1`.

## Coordonator

Conf. dr. Iulian Cîmpean
