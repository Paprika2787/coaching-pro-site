"""Contrôles de la vidéo de présentation sur l'accueil (carte 537 « Accueil du site : vidéo de présentation de
l'app », commentaires RG). Les fichiers publiés et leurs empreintes sont dans test_pages.py. Bibliothèque
standard seulement.
"""
import re
import unittest
from html.parser import HTMLParser

from test_accueil import blocs_webp, taille_webp
from test_pages import ACCUEIL, AFFICHES, RACINE, VIDEOS, page_accueil, toutes_les_pages

FORMATS = {"16-9": (1920, 1080), "9-16": (1080, 1920)}
MO = 1024 * 1024
TITRES = {"fr": "Coaching Pro en vidéo", "en": "Coaching Pro on video (in French)",
          "es": "Coaching Pro en vídeo (en francés)"}
NOMS = {"fr": "Vidéo de présentation de Coaching Pro, sans le son",
        "en": "Coaching Pro presentation video (in French), without sound",
        "es": "Vídeo de presentación de Coaching Pro (en francés), sin sonido"}
# Titres des neuf scènes, dans l'ordre de la vidéo ; en français, ceux qu'elle affiche.
SCENES = {
    "fr": ("Coaching Pro", "Tous vos clients, au même endroit", "Des programmes sur mesure",
           "Chaque progrès se voit", "Vos clients ont leur espace", "Chaque sortie compte",
           "Des repères pour bien manger", "Jusque sur la montre", "Coaching Pro"),
    "en": ("Coaching Pro", "All your clients in one place", "Tailor-made programs",
           "Every bit of progress shows", "Your clients have their own space", "Every run counts",
           "Guidelines for eating well", "Right to the watch", "Coaching Pro"),
    "es": ("Coaching Pro", "Todos sus clientes en un mismo lugar", "Programas a medida",
           "Cada progreso se ve", "Sus clientes tienen su espacio", "Cada salida cuenta",
           "Referencias para comer bien", "Hasta en el reloj", "Coaching Pro"),
}


class Videos(HTMLParser):
    """Attributs des balises <video>, et nombre de balises <details>."""

    def __init__(self, brut: str):
        super().__init__()
        self.videos, self.details = [], 0
        self.feed(brut)

    def handle_starttag(self, tag, attrs):
        if tag == "video":
            self.videos.append(dict(attrs))
        self.details += tag == "details"


def boites_mp4(octets: bytes) -> list[str]:
    """Types des boîtes de premier niveau d'un MP4, dans l'ordre : « ftyp », « moov », « mdat »…"""
    position, types = 0, []
    while position + 8 <= len(octets):
        taille = int.from_bytes(octets[position:position + 4], "big")
        types.append(octets[position + 4:position + 8].decode("latin-1"))
        if taille == 1:
            taille = int.from_bytes(octets[position + 8:position + 16], "big")
        if taille < 8:
            break
        position += taille
    return types


def section_video(langue: str) -> str:
    return re.search(r'<section class="video">.*?</section>', page_accueil(langue).brut, re.S).group(0)


class TestVideo(unittest.TestCase):
    def test_section_dans_les_trois_langues(self):  # RG1, RG2
        for langue, titre in TITRES.items():
            with self.subTest(langue=langue):
                brut = page_accueil(langue).brut
                self.assertIn(f"<h2>{titre}</h2>", section_video(langue))
                self.assertLess(brut.index('<ul class="faits">'), brut.index('<section class="video">'))
                self.assertLess(brut.index('<section class="video">'), brut.index('<div class="fonctions">'))

    def test_seulement_sur_l_accueil(self):  # RG1
        accueils = {page_accueil(langue).brut for langue in ACCUEIL}
        for _, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertEqual("video" in p.balises, p.brut in accueils)

    def test_lecteurs(self):  # RG2, RG3, RG5, RG7, RG9, RG10
        for langue in ACCUEIL:
            videos = Videos(section_video(langue)).videos
            self.assertEqual([v["class"] for v in videos], [f"video-{f}" for f in FORMATS], f"accueil {langue}")
            for (format_, (largeur, hauteur)), video in zip(FORMATS.items(), videos):
                with self.subTest(langue=langue, format=format_):
                    self.assertEqual(video, {
                        "class": f"video-{format_}", "controls": None, "playsinline": None, "preload": "none",
                        "poster": f"/assets/video/presentation-{format_}.webp",
                        "src": f"/assets/video/presentation-{format_}.mp4",
                        "width": str(largeur), "height": str(hauteur), "aria-label": NOMS[langue],
                    })

    def test_un_seul_format_affiche(self):  # RG3, RG4, RG6, RG11 (vidéo masquée hors focus) : par la feuille de style, sans script
        css = re.sub(r"/\*.*?\*/", "", (RACINE / "style.css").read_text(encoding="utf-8"), flags=re.S)
        large = re.search(r"@media \(min-width: 768px\) \{(.*?)\n\}", css, re.S).group(1)
        base = css[:css.index("@media (min-width: 768px)")]
        self.assertRegex(base, r"\.video-16-9 \{ display: none;")
        self.assertRegex(base, r"\.video-9-16 \{ display: block;")
        self.assertRegex(large, r"\.video-16-9 \{ display: block; \}")
        self.assertRegex(large, r"\.video-9-16 \{ display: none; \}")
        for regle in re.findall(r"[^{}]*\.video[^{]*\{[^}]*\}", css):
            self.assertNotRegex(regle, r"animation|transition")

    def test_tailles_a_l_ecran(self):  # RG9 : 16:9 sur toute la colonne, 9:16 tenue dans la hauteur visible
        css = (RACINE / "style.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.video-16-9 \{ display: none; width: 100%; aspect-ratio: 16 / 9; \}")
        self.assertRegex(css, r"\.video-9-16 \{[^}]*width: min\(100%, 360px, calc\(\(100svh - 32px\) \* 9 / 16\)\);"
                              r" aspect-ratio: 9 / 16; \}")

    def test_focus_visible(self):  # RG11 : aucun contour de focus retiré, sur la vidéo comme ailleurs
        css = (RACINE / "style.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"(?m)^:focus-visible \{ outline: 3px solid var\(--rouge\);")
        self.assertNotRegex(css, r"outline(?:-width|-style)?:\s*(?:none|0)\b")

    def test_contenu_en_texte(self):  # RG10
        for langue, titres in SCENES.items():
            with self.subTest(langue=langue):
                section = section_video(langue)
                self.assertEqual(Videos(section).details, 1)
                scenes = re.findall(r"<li><strong>(.*?)</strong> <span>(.*?)</span></li>", section)
                self.assertEqual(tuple(titre for titre, _ in scenes), titres)
                self.assertTrue(all(texte.strip() for _, texte in scenes))

    def test_fichiers_video(self):  # RG12 : taille, lecture avant la fin du téléchargement, métadonnées
        for video in sorted(VIDEOS):
            with self.subTest(video=video):
                octets = (RACINE / video).read_bytes()
                self.assertLessEqual(len(octets), 10 * MO)
                types = boites_mp4(octets)
                self.assertEqual(types[0], "ftyp")
                self.assertLess(types.index("moov"), types.index("mdat"))
                entete = octets[:octets.index(b"mdat")]
                for trace in (b"\xa9too", b"\xa9cmt", b"uuid", b"Remotion", b"Lavf"):
                    self.assertFalse(trace in entete, f"{video} : « {trace!r} » dans l'en-tête")
                # ffmpeg écrit une liste de métadonnées vide (boîte ilst de 8 octets) : rien d'autre n'y est admis.
                liste = entete.find(b"ilst")
                if liste != -1:
                    self.assertEqual(int.from_bytes(entete[liste - 4:liste], "big"), 8, f"{video} : métadonnées")

    def test_affiches(self):  # RG8
        for format_, taille in FORMATS.items():
            affiche = RACINE / f"assets/video/presentation-{format_}.webp"
            with self.subTest(format=format_):
                self.assertIn(str(affiche.relative_to(RACINE)), AFFICHES)
                self.assertEqual(taille_webp(affiche), taille)
                self.assertEqual(set(blocs_webp(affiche)) & {"EXIF", "XMP"}, set())
                self.assertLessEqual(affiche.stat().st_size, 200 * 1024)

    def test_procedure_de_remplacement(self):  # RG13
        regles = (RACINE / ".claude/rules/images.md").read_text(encoding="utf-8")
        for fichier in sorted(VIDEOS | AFFICHES):
            with self.subTest(fichier=fichier):
                self.assertIn(fichier, regles)
        self.assertIn("-map_metadata -1", regles)


if __name__ == "__main__":
    unittest.main()
