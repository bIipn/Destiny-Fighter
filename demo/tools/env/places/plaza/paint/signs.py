"""Signs of the town, painted by hand on walls and boards or printed on cheap paper. Our own words, no brand, nobody real."""

import numpy as np

from atlas import SIGNS_PX
from shapes import BIRD, PIG
from tex.canvas import *

CREAM, INK, RED, OCHRE, BLUE, GREEN, PINK, WHITE = (srgb(*c) for c in ((232, 218, 188), (34, 28, 26), (168, 34, 26), (222, 150, 44), (28, 78, 122), (26, 92, 66), (196, 62, 96), (238, 232, 218)))


class Board:
    def __init__(self, name, ground, seed):
        _, _, self.w, self.h = SIGNS_PX[name]
        self.seed = seed
        self.a = np.ones((self.h, self.w, 3), np.float32) * np.asarray(ground, np.float32)

    def over(self, mask, color, much=1.0):
        self.a = mix(self.a, np.asarray(color, np.float32), np.clip(mask * much, 0, 1)[..., None])
        return self

    def poly(self, points, color, much=1.0):
        return self.over(shape((self.h, self.w), points), color, much)

    def box(self, x, y, w, h, color, much=1.0):
        return self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, much)

    def oval(self, x, y, rx, ry, color, much=1.0):
        t = np.linspace(0, 2 * np.pi, 48)
        return self.poly(np.stack([x + rx * np.cos(t), y + ry * np.sin(t)], -1), color, much)

    def letters(self, words, font, px, x, y, **options):
        """Words that never run over the edge of the board."""
        options.setdefault("fit", 2 * min(x, self.w - x) - 0.07 * self.w if options.get("anchor", "mm") == "mm" else None)
        return text((self.h, self.w), words, font, px, x, y, **options)

    def say(self, words, font, px, x, y, color, much=1.0, **options):
        return self.over(self.letters(words, font, px, x, y, **options), color, much)

    def brush(self, words, font, px, x, y, color, drop=None, rim=None, d=(4, 4), **options):
        """Sign painter's letters: a drop shade to one side, a thin rim, strokes that thin out where the brush ran dry."""
        m = self.letters(words, font, px, x, y, **options)
        if drop is not None:
            s = m.copy()
            for k in range(1, max(d) + 1):
                s = np.maximum(s, np.roll(np.roll(m, int(round(d[1] * k / max(d))), 0), int(round(d[0] * k / max(d))), 1))
            self.over(s, drop)
        if rim is not None:
            self.over(clamp(blur(m, 1.6) * 3.2), rim)
        dry = 0.80 + 0.35 * noise((self.h, self.w), (6, 40), self.seed + len(words), 3)
        return self.over(m * clamp(dry), color)

    def figure(self, outline, x, y, k, color, flip=1):
        return self.poly([(x + px * k * flip, y + py * k) for px, py in outline], color)

    def old(self, flakes=0.5, dirt=0.35, under=(0.55, 0.47, 0.36)):
        """Sun, rain and dust: a little paint comes off, the rest fades."""
        s = (self.h, self.w)
        n_, f = noise(s, (max(2, self.h // 70), max(2, self.w // 70)), self.seed, 4), noise(s, (self.h // 11 + 1, self.w // 11 + 1), self.seed + 1, 4)
        self.a = self.a * (0.86 + 0.24 * n_)[..., None]
        off = step(0.72, 0.755, f * 0.52 + n_ * 0.48 + flakes * 0.16)
        self.a = mix(self.a, np.asarray(under, np.float32) * (0.8 + 0.4 * f)[..., None], off[..., None] * 0.85)
        down = noise(s, (2, self.w // 14 + 1), self.seed + 2, 3)
        self.a = mix(self.a, np.float32([0.16, 0.12, 0.09]), (step(0.55, 0.95, down) * dirt)[..., None])
        return self.a

    def paper(self, worn=1.0):
        """Cheap print: folds, a torn corner, the wall showing through the paste."""
        s = (self.h, self.w)
        n_ = noise(s, 9, self.seed, 4)
        ridge = np.abs(noise(s, (7, 5), self.seed + 3, 3) - 0.5)
        self.a = self.a * (0.90 + 0.16 * n_ - 0.16 * worn * clamp(1 - ridge * 40))[..., None]
        for y in (self.h // 2, self.h // 4):
            self.a[y : y + 2] *= 0.86
        y, x = np.mgrid[0 : self.h, 0 : self.w]
        edge = np.minimum(np.minimum(x, self.w - 1 - x), np.minimum(y, self.h - 1 - y)) + (noise(s, 26, self.seed + 5, 3) - 0.5) * 16
        corner = (x / self.w * 1.5 + y / self.h) < 0.13 + 0.06 * noise(s, 30, self.seed + 6, 3)
        gone = np.maximum(clamp(3 - edge), corner * worn)
        self.a = mix(self.a, np.float32([0.42, 0.33, 0.23]) * (0.8 + 0.4 * n_)[..., None], gone[..., None])
        return self.a


def names(out):
    """The four boards over the shops."""
    b = Board("pan", OCHRE, 201)
    b.box(8, 8, 984, 134, srgb(118, 40, 28)).box(14, 14, 972, 122, srgb(232, 170, 74))
    b.brush("Panadería", "script", 92, 272, 72, CREAM, srgb(96, 30, 22), None, (5, 5), fit=330).brush("LA MADRUGADA", "slab", 62, 684, 75, srgb(126, 32, 24), srgb(244, 214, 150), None, (3, 3), fit=450)
    for x in (64, 944):  # an ear of wheat on both sides
        for k in range(6):
            for s in (-1, 1):
                b.oval(x + s * 9, 36 + k * 14, 8, 6, srgb(140, 74, 24))
        b.box(x - 1.5, 30, 3, 104, srgb(140, 74, 24))
    out["pan"] = b.old()
    b = Board("abarrotes", GREEN, 211)
    b.box(10, 10, 980, 130, srgb(238, 226, 190)).box(16, 16, 968, 118, srgb(30, 98, 74))
    b.brush("ABARROTES", "west", 84, 318, 76, srgb(246, 220, 130), srgb(10, 40, 30), None, (5, 5), fit=540).brush("La Cuesta", "script", 88, 788, 74, WHITE, srgb(150, 32, 26), None, (4, 4), fit=310)
    out["abarrotes"] = b.old()
    b = Board("barro", srgb(226, 208, 176), 221)
    b.box(0, 0, 1000, 12, srgb(160, 70, 40)).box(0, 138, 1000, 12, srgb(160, 70, 40))
    b.brush("BARRO Y LUMBRE", "slab", 74, 400, 58, srgb(164, 66, 36), srgb(60, 26, 18), None, (4, 4), fit=700).say("ALFARERÍA · JARROS · CAZUELAS · ALCANCÍAS", "narrow", 34, 400, 116, INK, fit=640)
    b.figure(PIG, 890, 78, 150, srgb(172, 78, 44)).box(878, 46, 30, 4, INK).oval(939, 66, 2.6, 2.6, INK)
    out["barro"] = b.old()
    b = Board("pelu", BLUE, 231)
    b.box(8, 8, 984, 134, WHITE).box(16, 16, 968, 118, srgb(34, 92, 138))
    b.brush("Peluquería", "script", 88, 262, 72, WHITE, srgb(10, 34, 60), None, (4, 4), fit=360).brush("DE CONFIANZA", "slab", 64, 690, 75, srgb(246, 206, 92), srgb(10, 34, 60), None, (4, 4), fit=440)
    for x in (40, 946):
        for k in range(-2, 8):
            b.over(shape((150, 1000), [(x - 9, 20 + k * 18), (x + 9, 8 + k * 18), (x + 9, 16 + k * 18), (x - 9, 28 + k * 18)]) * shape((150, 1000), [(x - 9, 24), (x + 9, 24), (x + 9, 126), (x - 9, 126)]), (RED, WHITE, WHITE)[k % 3] if k % 3 else RED)
    out["pelu"] = b.old()


def posters(out):
    b = Board("fiestas", srgb(244, 186, 52), 241)
    b.box(10, 10, 280, 420, srgb(226, 66, 40)).box(16, 16, 268, 408, srgb(246, 196, 70))
    b.say("GRANDES", "narrow", 38, 150, 44, INK).brush("FIESTAS", "west", 62, 150, 92, srgb(190, 30, 30), srgb(252, 236, 190), None, (3, 3)).brush("PATRONALES", "slab", 37, 150, 142, srgb(24, 74, 104), srgb(252, 236, 190), None, (2, 2))
    b.box(16, 168, 268, 48, srgb(24, 74, 104)).say("TIERRA QUEMADA", "narrow", 46, 150, 194, srgb(252, 236, 190))
    b.say("JALISCO", "narrow", 30, 150, 236, INK)
    for y, q in ((268, "16 AL 25 DE JULIO"), (298, "BANDA · DANZA · CASTILLO"), (326, "KERMÉS EN LOS PORTALES"), (354, "FUNCIÓN DE BOX · DÍA 25")):
        b.say(q, "narrow", 27, 150, y, INK if y != 354 else srgb(180, 24, 24))
    for x in (44, 256):
        b.figure(BIRD, x if x < 150 else x, 396, 74, srgb(20, 120, 120), 1 if x < 150 else -1)
    for k in range(8):
        a = k * np.pi / 4
        b.oval(150 + 15 * np.cos(a), 392 + 15 * np.sin(a), 8, 8, srgb(206, 40, 90))
    b.oval(150, 392, 7, 7, srgb(252, 236, 190))
    out["fiestas"] = b.paper()
    b = Board("box", srgb(236, 224, 196), 251)
    b.box(0, 0, 300, 118, srgb(186, 32, 26)).box(0, 118, 300, 9, INK)
    b.brush("FUNCIÓN", "slab", 50, 150, 38, srgb(252, 238, 200), INK, None, (3, 3)).brush("DE BOX", "slab", 48, 150, 88, srgb(252, 214, 84), INK, None, (3, 3))
    b.say("FIESTAS PATRONALES · TIERRA QUEMADA", "narrow", 20, 150, 142, INK)
    b.brush("MEDINA", "west", 54, 150, 188, srgb(24, 62, 106)).say("vs.", "script", 40, 150, 226, srgb(186, 32, 26)).brush("ESCALANTE", "west", 43, 150, 264, srgb(24, 62, 106))
    b.box(20, 294, 260, 28, INK).say("BOONE ESCALANTE · GIMNASIO LA LUMBRE", "narrow", 18, 150, 309, srgb(252, 238, 200))
    b.say("EN LA PLAZA · DÍA 25 · 9 DE LA NOCHE", "narrow", 21, 150, 340, INK).say("ENTRADA LIBRE", "slab", 29, 150, 372, srgb(186, 32, 26)).say("trae tu silla", "marker", 22, 118, 408, srgb(24, 62, 106), fit=170)
    c, t = (250, 398), np.linspace(0, 2 * np.pi, 40)  # the commission's rubber stamp
    for r in (30, 25):
        m = shape((440, 300), np.stack([c[0] + r * np.cos(t), c[1] + r * np.sin(t)], -1)) - shape((440, 300), np.stack([c[0] + (r - 2) * np.cos(t), c[1] + (r - 2) * np.sin(t)], -1))
        b.over(m, srgb(90, 40, 130), 0.75)
    b.say("COMISIÓN", "narrow", 14, 250, 390, srgb(90, 40, 130), 0.8, turn=12, fit=44).say("AUTORIZADO", "narrow", 12, 250, 405, srgb(90, 40, 130), 0.8, turn=12, fit=44)
    out["box"] = b.paper(0.7)
    b = Board("cine", srgb(28, 44, 86), 261)
    b.poly([(150, 56), (286, 250), (14, 250)], srgb(246, 220, 140), 0.35).box(50, 150, 200, 112, srgb(238, 236, 224))
    b.figure(PIG, 142, 210, 170, srgb(30, 34, 52)).brush("CINE", "slab", 76, 150, 56, srgb(250, 214, 92), srgb(10, 16, 34), None, (4, 4)).say("EN EL KIOSKO", "narrow", 42, 150, 112, WHITE)
    b.say("TODOS LOS VIERNES", "narrow", 34, 150, 292, srgb(250, 214, 92)).say("8 DE LA NOCHE", "narrow", 34, 150, 326, WHITE).say("Gratis", "script", 62, 150, 374, srgb(246, 120, 90)).say("si llueve, no hay", "marker", 20, 150, 418, WHITE)
    out["cine"] = b.paper()


def walls(out):
    b = Board("mural", srgb(222, 206, 176), 271)
    b.box(0, 0, 700, 440, srgb(226, 210, 180)).box(0, 392, 700, 48, srgb(150, 62, 38))
    b.brush("JARROS", "slab", 62, 205, 62, srgb(28, 86, 122), srgb(240, 230, 206), None, (3, 3), fit=300).brush("MACETAS", "slab", 62, 205, 142, srgb(160, 60, 36), srgb(240, 230, 206), None, (3, 3), fit=340).brush("ALCANCÍAS", "slab", 62, 205, 222, srgb(28, 104, 76), srgb(240, 230, 206), None, (3, 3), fit=350)
    b.say("hechos aquí, con barro de aquí", "script", 50, 350, 318, INK).say("BARRIO DEL HORNO · A LA VUELTA", "narrow", 36, 350, 417, srgb(244, 226, 186))
    b.figure(PIG, 556, 190, 250, srgb(176, 82, 48)).box(532, 138, 52, 7, INK).oval(638, 168, 4.5, 4.5, INK).oval(652, 180, 3, 3, INK)
    for k in range(6):
        a = k * np.pi / 3
        b.oval(540 + 21 * np.cos(a), 196 + 21 * np.sin(a), 10, 10, srgb(240, 190, 70))
    b.oval(540, 196, 9, 9, srgb(200, 40, 60))
    b.oval(566, 92, 20, 20, srgb(226, 168, 40)).oval(566, 92, 14, 14, srgb(244, 200, 90))
    out["mural"] = b.old(0.8, 0.45)
    b = Board("menu", srgb(40, 46, 42), 281)
    b.box(0, 0, 380, 440, srgb(118, 74, 40)).box(14, 14, 352, 412, srgb(36, 42, 39))
    chalk = srgb(226, 224, 208)
    b.say("Birria", "script", 98, 190, 66, srgb(244, 190, 90)).say("DE RES Y DE CHIVO", "marker", 27, 190, 132, chalk)
    for y, q, c in ((186, "PLATO", "90"), (226, "TACOS (3)", "55"), (266, "QUESABIRRIA", "40"), (306, "CONSOMÉ", "30"), (346, "CAFÉ DE OLLA", "20")):
        b.say(q, "marker", 27, 34, y, chalk, 0.9, anchor="lm", fit=218).say("$" + c, "marker", 27, 346, y, srgb(244, 190, 90), 0.95, anchor="rm")
    b.say("¡pásele!", "script", 56, 190, 397, srgb(240, 130, 110))
    b.a *= (0.86 + 0.3 * noise((440, 380), 30, 282, 3))[..., None]
    out["menu"] = b.a


def small(out):
    b = Board("gimnasio", srgb(150, 28, 26), 291)
    b.box(6, 6, 888, 108, srgb(244, 226, 180)).box(10, 10, 880, 100, srgb(158, 32, 28))
    out["gimnasio"] = b.brush("GIMNASIO LA LUMBRE", "slab", 68, 450, 62, srgb(248, 224, 160), srgb(60, 10, 12), None, (4, 4)).old(0.2)
    b = Board("pronto", WHITE, 292)
    out["pronto"] = b.say("PRÓXIMAMENTE", "narrow", 104, 350, 62, srgb(30, 110, 160)).a
    b = Board("renta", WHITE, 293)
    out["renta"] = b.say("SE RENTA", "marker", 38, 100, 36, RED).say("CUARTO", "marker", 38, 100, 80, INK).paper(0.5)
    b = Board("calle", srgb(24, 62, 120), 294)
    b.box(5, 5, 200, 110, WHITE).box(9, 9, 192, 102, srgb(24, 62, 120))
    out["calle"] = b.say("CALLE", "narrow", 30, 105, 34, WHITE).say("DEL HORNO", "narrow", 44, 105, 76, WHITE).old(0.1, 0.2, (0.2, 0.1, 0.06))
    b = Board("rifa", srgb(248, 232, 120), 295)
    out["rifa"] = b.say("GRAN RIFA", "slab", 30, 110, 30, RED).say("1 BICICLETA", "marker", 25, 110, 66, INK).say("boletos aquí $10", "marker", 19, 110, 98, INK).paper(0.4)
    b = Board("horario", WHITE, 296)
    out["horario"] = b.say("ABIERTO", "slab", 34, 110, 34, GREEN).say("7 a 3 y 5 a 9", "marker", 26, 110, 80, INK).a
    b = Board("agua", srgb(246, 240, 224), 297)
    out["agua"] = b.brush("Aguas Frescas", "script", 50, 150, 40, srgb(200, 40, 80)).say("JAMAICA · TAMARINDO · LIMÓN", "narrow", 25, 150, 90, srgb(24, 100, 80)).old(0.2, 0.2)
    b = Board("globos", srgb(250, 210, 90), 298)
    out["globos"] = b.brush("ELOTES", "west", 56, 150, 44, srgb(30, 110, 60), srgb(250, 244, 210), None, (3, 3)).say("con chile, limón y queso", "marker", 20, 150, 96, srgb(170, 40, 30)).old(0.2, 0.2)
    b = Board("hielo", srgb(210, 226, 232), 299)
    out["hielo"] = b.brush("HIELO", "slab", 66, 130, 62, srgb(20, 80, 140), WHITE, None, (3, 3)).old(0.3, 0.3)
    b = Board("bano", WHITE, 300)
    out["bano"] = b.say("BAÑOS $5", "marker", 40, 100, 42, INK).say("al fondo", "marker", 26, 100, 88, RED).a


def signs():
    out, sheet = {}, np.ones((1024, 2048, 3), np.float32) * 0.2
    for paint in (names, posters, walls, small):
        paint(out)
    for name, (x, y, w, h) in SIGNS_PX.items():
        sheet[y : y + h, x : x + w] = out[name]
    save_color("signs", sheet, 90)
