"""La mémoire résidente d'un processus, en Mio : la conversion de ``ru_maxrss``, écrite une fois.

Le noyau compte ``ru_maxrss`` en octets sur macOS et en Kio sous Linux. Tout se dit en Mio
(2²⁰ octets), l'unité de ``MemoryMax=512M`` : un maximum se compare ainsi au plafond d'une unité
systemd sans conversion. Ce module n'importe que la bibliothèque standard.
"""

from __future__ import annotations

import sys

OCTETS_PAR_MIO = 1 << 20


def en_mio(ru_maxrss: int) -> int:
    """Une valeur de ``ru_maxrss`` (``getrusage``, ``wait4``) en Mio, sur cette plateforme."""
    return int(ru_maxrss) * (1 if sys.platform == "darwin" else 1024) // OCTETS_PAR_MIO


def maximum_mio(qui: int | None = None) -> int:
    """Le résident maximal depuis le départ, en Mio : ce processus, ou ``RUSAGE_CHILDREN``.

    Il ne décroît jamais. Pour les sous-processus, c'est celui du plus gros, pas leur somme.
    """
    import resource

    return en_mio(resource.getrusage(resource.RUSAGE_SELF if qui is None else qui).ru_maxrss)
