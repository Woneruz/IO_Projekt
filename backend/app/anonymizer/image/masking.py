"""Nieodwracalne maskowanie twarzy w klatce (WF-10).

Dwie metody do wyboru:
- "pixelate": pikselizacja grubymi blokami (twarz dzielona na najwyżej 8 x 8 bloków),
- "fill": jednolite wypełnienie kolorem.

Obie nadpisują piksele w klatce, więc oryginału nie da się odtworzyć z wyniku.
Prostokąt z detektora jest ciasny, dlatego przed maskowaniem powiększamy go
o margines (domyślnie 15% z każdej strony), żeby zakryć też brzegi twarzy.
"""
import cv2

from .faces import _clip

METHODS = ("pixelate", "fill")


def expand_box(x, y, w, h, margin, frame_w, frame_h):
    """Powiększa prostokąt o margines (ułamek szerokości/wysokości) i przycina do klatki."""
    dx, dy = int(round(w * margin)), int(round(h * margin))
    return _clip(x - dx, y - dy, w + 2 * dx, h + 2 * dy, frame_w, frame_h)


def _pixelate(region, blocks):
    """Zmniejsza fragment do blocks x blocks pikseli i powiększa z powrotem bez wygładzania."""
    h, w = region.shape[:2]
    small = cv2.resize(region, (min(blocks, w), min(blocks, h)),
                       interpolation=cv2.INTER_AREA)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)


def mask_faces(frame, faces, method="pixelate", margin=0.15, blocks=8,
               color=(0, 0, 0)):
    """Maskuje twarze w klatce BGR w miejscu i zwraca tę samą klatkę.

    faces: obiekty z polami x, y, w, h (Detection z faces.py albo TrackedFace
    z tracking.py). color: kolor wypełnienia BGR dla metody "fill".
    """
    if method not in METHODS:
        raise ValueError(f"Nieznana metoda maskowania: {method!r}, dostępne: {METHODS}")
    frame_h, frame_w = frame.shape[:2]
    for f in faces:
        x, y, w, h = expand_box(f.x, f.y, f.w, f.h, margin, frame_w, frame_h)
        if w <= 0 or h <= 0:
            continue
        if method == "fill":
            frame[y:y + h, x:x + w] = color
        else:
            frame[y:y + h, x:x + w] = _pixelate(frame[y:y + h, x:x + w], blocks)
    return frame
