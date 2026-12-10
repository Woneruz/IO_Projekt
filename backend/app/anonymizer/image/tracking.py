"""Śledzenie twarzy między klatkami (WF-09).

Wykrycia z kolejnych klatek łączymy w ścieżki (Track), każda ze stałym numerem.
Dopasowanie odbywa się po pokryciu prostokątów (IoU): wykrycie trafia do ścieżki,
której przewidywane położenie najbardziej się z nim pokrywa.

Gdy detektor chwilowo nie widzi twarzy (odwrócona głowa, rozmycie ruchu),
ścieżka nie znika od razu: przez max_missed klatek przesuwamy prostokąt z ostatnią
znaną prędkością i nadal go zwracamy, żeby maska nie mrugała (T-06).
"""
from dataclasses import dataclass

from .faces import Detection, _clip


@dataclass
class Track:
    """Stan ścieżki jednej twarzy wewnątrz trackera."""
    track_id: int
    x: float
    y: float
    w: float
    h: float
    score: float          # pewność ostatniego wykrycia
    vx: float = 0.0       # prędkość środka w pikselach na klatkę (wygładzona)
    vy: float = 0.0
    missed: int = 0       # ile klatek z rzędu bez wykrycia
    hits: int = 1         # ile razy wykryta w sumie
    last_center: tuple = None  # środek z ostatniego prawdziwego wykrycia

    def __post_init__(self):
        if self.last_center is None:
            self.last_center = self.center

    @property
    def center(self):
        return self.x + self.w / 2, self.y + self.h / 2


@dataclass
class TrackedFace:
    """Twarz do zamaskowania w bieżącej klatce (wynik FaceTracker.update)."""
    track_id: int
    x: int
    y: int
    w: int
    h: int
    predicted: bool  # True: detektor jej teraz nie widział, położenie przewidziane


def iou(a, b):
    """Pokrycie dwóch prostokątów (x, y, w, h): pole części wspólnej / pole sumy."""
    ax2, ay2 = a[0] + a[2], a[1] + a[3]
    bx2, by2 = b[0] + b[2], b[1] + b[3]
    iw = min(ax2, bx2) - max(a[0], b[0])
    ih = min(ay2, by2) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    return inter / (a[2] * a[3] + b[2] * b[3] - inter)


class FaceTracker:
    """Łączy wykrycia twarzy w ścieżki. Jedna instancja na jeden film."""

    def __init__(self, iou_threshold=0.3, max_missed=15, smoothing=0.5):
        # iou_threshold: minimalne pokrycie, żeby uznać wykrycie za tę samą twarz.
        # max_missed: ile klatek bez wykrycia trzymamy ścieżkę (15 = 0,5 s przy 30 kl./s).
        # smoothing: jak mocno nowa prędkość zastępuje starą (0..1).
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self.smoothing = smoothing
        self._tracks = []
        self._next_id = 1

    def update(self, detections, frame_size=None):
        """Przyjmuje wykrycia z bieżącej klatki, zwraca listę TrackedFace do zamaskowania.

        frame_size=(szerokość, wysokość) przycina przewidziane prostokąty do klatki.
        """
        # 1. Przesuwamy każdą ścieżkę tam, gdzie powinna być w tej klatce.
        for t in self._tracks:
            t.x += t.vx
            t.y += t.vy

        # 2. Dopasowanie zachłanne: najpierw pary o największym pokryciu.
        pary = []
        for ti, t in enumerate(self._tracks):
            for di, d in enumerate(detections):
                pokrycie = iou((t.x, t.y, t.w, t.h), (d.x, d.y, d.w, d.h))
                if pokrycie >= self.iou_threshold:
                    pary.append((pokrycie, ti, di))
        pary.sort(reverse=True)
        uzyte_t, uzyte_d = set(), set()
        for _, ti, di in pary:
            if ti in uzyte_t or di in uzyte_d:
                continue
            uzyte_t.add(ti)
            uzyte_d.add(di)
            self._dopasuj(self._tracks[ti], detections[di])

        # 3. Ścieżki bez wykrycia: liczymy chybienia, za stare usuwamy.
        for ti, t in enumerate(self._tracks):
            if ti not in uzyte_t:
                t.missed += 1
        self._tracks = [t for t in self._tracks if t.missed <= self.max_missed]

        # 4. Wykrycia bez ścieżki zakładają nowe ścieżki (nowa osoba w kadrze).
        for di, d in enumerate(detections):
            if di not in uzyte_d:
                self._tracks.append(Track(self._next_id, d.x, d.y, d.w, d.h, d.score))
                self._next_id += 1

        wynik = []
        for t in self._tracks:
            x, y, w, h = (int(round(v)) for v in (t.x, t.y, t.w, t.h))
            if frame_size is not None:
                x, y, w, h = _clip(x, y, w, h, frame_size[0], frame_size[1])
            if w > 0 and h > 0:  # ścieżka mogła wyjechać całkiem poza kadr
                wynik.append(TrackedFace(t.track_id, x, y, w, h, t.missed > 0))
        return wynik

    def _dopasuj(self, t, d: Detection):
        """Aktualizuje ścieżkę nowym wykryciem i przelicza prędkość."""
        # Przesunięcie środka od ostatniego wykrycia, rozłożone na klatki przerwy
        klatki = t.missed + 1
        stary_sx, stary_sy = t.last_center
        nowe_vx = (d.x + d.w / 2 - stary_sx) / klatki
        nowe_vy = (d.y + d.h / 2 - stary_sy) / klatki
        a = self.smoothing
        t.vx = a * nowe_vx + (1 - a) * t.vx
        t.vy = a * nowe_vy + (1 - a) * t.vy
        t.x, t.y, t.w, t.h, t.score = d.x, d.y, d.w, d.h, d.score
        t.last_center = t.center
        t.missed = 0
        t.hits += 1
