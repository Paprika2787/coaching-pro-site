"""Contrôles des sections de l'accueil : devis et factures (« Gestion d'activité » sur le site, « Facturation »
dans l'app) et Statistiques (carte 494, commentaires RG), puis les autres fonctions de l'app et leurs captures. Les images publiées et leurs
empreintes restent dans test_pages.py. Bibliothèque standard seulement.
"""
import html
import re
import tempfile
import unittest
from pathlib import Path

from test_pages import ACCUEIL, CAPTURES, RACINE, Page, page_accueil

# Deux dernières sections de fonctions de chaque accueil, dans l'ordre (RG6, RG7) : écran, titre, texte et
# texte alternatif. Les captures montrent des montants : leur texte alternatif les dit « données d'exemple ».
SECTIONS = {
    "fr": (
        ("facturation", "Gestion d'activité",
         "Créez un devis ou une facture, suivez son statut et partagez le PDF avec votre client.",
         "Écran de l'app : la liste des factures et des devis, avec leur statut, avec des données d'exemple"),
        ("statistiques", "Votre activité en chiffres",
         "Séances, temps, clients actifs et chiffre d'affaires, sur 7 jours, 30 jours ou 12 mois.",
         "Écran de l'app : les statistiques du coach sur 30 jours, avec des données d'exemple"),
    ),
    "en": (
        ("facturation", "Business management",
         "Create a quote or an invoice, track its status and share the PDF with your client.",
         "App screen (in French): the list of invoices and quotes, with their status, with sample data"),
        ("statistiques", "Your activity in figures",
         "Sessions, time, active clients and revenue, over 7 days, 30 days or 12 months.",
         "App screen (in French): the coach's statistics over 30 days, with sample data"),
    ),
    "es": (
        ("facturation", "Gestión de la actividad",
         "Cree un presupuesto o una factura, siga su estado y comparta el PDF con su cliente.",
         "Pantalla de la app (en francés): la lista de facturas y presupuestos, con su estado, con datos de ejemplo"),
        ("statistiques", "Su actividad en cifras",
         "Sesiones, tiempo, clientes activos e ingresos, en 7 días, 30 días o 12 meses.",
         "Pantalla de la app (en francés): las estadísticas del coach en 30 días, con datos de ejemplo"),
    ),
}
# Ordre des sections de fonctions, le même dans les trois langues, et taille affichée de chaque capture
# (les captures nettes ont le double de pixels) dans son cadre.
ORDRE = ("clients", "programmes", "exercices", "seance-guidee", "programmes-client", "carte-joueur", "running",
         "nutrition", "montre-agenda", "montre-seance", "facturation", "statistiques")
TAILLES = {"clients": (683, 512, "tablette"), "carte-joueur": (390, 259, "vignette"),
           "montre-agenda": (208, 248, "montre"), "montre-seance": (208, 248, "montre")}
TELEPHONE = (390, 844, "telephone")
# Captures qui montrent des mesures, des notes ou des montants : leur texte alternatif le dit.
DONNEES_EXEMPLE = {"clients", "carte-joueur", "running", "nutrition", "montre-agenda", "facturation", "statistiques"}
MENTION_EXEMPLE = {"fr": "données d'exemple", "en": "sample data", "es": "datos de ejemplo"}
# Le module nutrition donne des repères : la section reprend la réserve de l'app.
RESERVE_NUTRITION = {"fr": "Ce n'est ni un avis médical ni un régime.",
                     "en": "It is neither medical advice nor a diet.",
                     "es": "No es ni un consejo médico ni una dieta."}
AUSSI = {"fr": "Et aussi dans l'app", "en": "Also in the app", "es": "Y además en la app"}
# Textes interdits sur l'accueil (RG9). Paiement et abonnement : l'app est gratuite et aucun paiement n'y transite
# (CGU de l'app). Facturation électronique : l'app ne la propose pas. « Payée », statut d'une facture,
# « página » et « correo electrónico » restent permis.
TEXTES_INTERDITS = {
    "fr": r"\bpa(?:ie|ye|yant|yons)|abonne|\be-?factur|factur\w*\s+électronique",
    "en": r"\bpaid\b|\bpay(?:ing|s|ment\w*)?\b|subscri|\be-?invoic|electronic\s+invoic",
    "es": r"\bpag(?:o|a|ue)|suscri|\babono|\be-?factur|factur\w*\s+electrónica",
}
INTERDITS = (
    ("fr", "Facturation électronique"), ("fr", "Paiement dans l'app"), ("fr", "Sans abonnement"),
    ("fr", "Vos clients vous paient dans l'app"), ("fr", "Faites-vous payer"),
    ("en", "In-app payments"), ("en", "Subscription"), ("en", "Electronic invoicing"), ("en", "Get paid in the app"),
    ("es", "Pagos en la app"), ("es", "Suscripción"), ("es", "Facturación electrónica"),
    ("es", "Sus clientes le pagan en la app"),
)
PERMIS = (("fr", "Facture payée, dans tous les pays"), ("en", "Your quotes and invoices in one place"),
          ("es", "Invite a un cliente por correo electrónico desde esta página"))


def textes_interdits(langue: str, page: Page) -> list[str]:
    """Passages interdits du texte et des textes alternatifs d'une page."""
    textes = [page.texte_separe, *(alt or "" for _, alt, _ in page.images)]
    return [m.group(0) for texte in textes
            for m in re.finditer(TEXTES_INTERDITS[langue], texte, re.IGNORECASE)]


def blocs_webp(chemin: Path) -> list[str]:
    """Types des blocs d'un fichier WebP (RIFF), dans l'ordre : « VP8 », « EXIF », « XMP »…"""
    octets, position, blocs = chemin.read_bytes(), 12, []
    while position + 8 <= len(octets):
        taille = int.from_bytes(octets[position + 4:position + 8], "little")
        blocs.append(octets[position:position + 4].decode("ascii").strip())
        position += 8 + taille + taille % 2
    return blocs


def taille_webp(chemin: Path) -> tuple[int, int]:
    """Largeur et hauteur d'un WebP avec perte (bloc « VP8 » en tête de fichier)."""
    octets = chemin.read_bytes()
    if octets[12:16] != b"VP8 " or octets[23:26] != b"\x9d\x01\x2a":
        raise ValueError(f"WebP sans bloc VP8 en tête : {chemin.name}")
    return (int.from_bytes(octets[26:28], "little") & 0x3FFF, int.from_bytes(octets[28:30], "little") & 0x3FFF)


class TestSectionsAccueil(unittest.TestCase):
    def test_sections_facturation_et_statistiques(self):  # RG6, RG7, RG10
        for langue, sections in SECTIONS.items():
            brut = page_accueil(langue).brut
            debut = brut.index("/assets/ecrans/programmes-client.webp")
            for ecran, titre, texte, alt in sections:
                with self.subTest(langue=langue, ecran=ecran):
                    section = (f'<section class="fonction"><div class="fonction-texte"><h2>{html.escape(titre)}</h2>'
                               f'<p>{html.escape(texte)}</p></div><figure class="telephone">'
                               f'<img src="/assets/ecrans/{ecran}.webp" alt="{html.escape(alt)}" '
                               f'width="390" height="844"></figure></section>')
                    self.assertIn(section, brut)
                    # Après les trois sections existantes, Facturation puis Statistiques.
                    self.assertGreater(brut.index(section), debut)
                    debut = brut.index(section)

    def test_ordre_des_fonctions(self):
        for langue in ACCUEIL:
            with self.subTest(langue=langue):
                brut = page_accueil(langue).brut
                fonctions = brut[brut.index('<div class="fonctions">'):brut.index('<section class="aussi">')]
                self.assertEqual(tuple(re.findall(r'src="/assets/ecrans/([\w-]+)\.webp"', fonctions)), ORDRE)

    def test_nom_de_la_facturation(self):  # « Gestion d'activité » sur le site seulement
        for langue, ancien in (("fr", "Vos devis et vos factures"), ("en", "Your quotes and invoices"),
                               ("es", "Sus presupuestos y facturas")):
            with self.subTest(langue=langue):
                p = page_accueil(langue)
                self.assertNotIn(ancien, p.texte)
                self.assertNotRegex(p.texte, r"(?i)\bfacturation\b|\bbilling\b|\bfacturación\b")

    def test_dimensions_des_captures(self):  # RG10
        for langue in ACCUEIL:
            brut = page_accueil(langue).brut
            for capture in sorted(CAPTURES):
                largeur, hauteur, cadre = TAILLES.get(Path(capture).stem, TELEPHONE)
                with self.subTest(langue=langue, capture=capture):
                    self.assertRegex(brut, f'<figure class="{cadre}[^"]*"><img src="/{re.escape(capture)}" '
                                           f'[^>]*width="{largeur}" height="{hauteur}">')

    def test_proportions_des_captures(self):  # l'image n'est pas déformée, et a au moins un pixel par point
        for capture in sorted(CAPTURES):
            with self.subTest(capture=capture):
                largeur, hauteur, _ = TAILLES.get(Path(capture).stem, TELEPHONE)
                reelle, haute = taille_webp(RACINE / capture)
                self.assertGreaterEqual(reelle, largeur)
                self.assertAlmostEqual(reelle / haute, largeur / hauteur, delta=0.001)

    def test_donnees_d_exemple(self):  # écrit aussi à l'écran, au-dessus des captures
        for langue in ACCUEIL:
            note = re.search(r'<p class="note-captures">(.*?)</p>\n<div class="fonctions">', page_accueil(langue).brut)
            self.assertIn(MENTION_EXEMPLE[langue], html.unescape(note.group(1)))
            alts = {Path(src).stem: alt for src, alt, _ in page_accueil(langue).images}
            for ecran in sorted(DONNEES_EXEMPLE):
                with self.subTest(langue=langue, ecran=ecran):
                    self.assertIn(MENTION_EXEMPLE[langue], alts[ecran])

    def test_reserve_du_module_nutrition(self):
        for langue in ACCUEIL:
            with self.subTest(langue=langue):
                brut = page_accueil(langue).brut
                image = brut.index("/assets/ecrans/nutrition.webp")
                section = brut[brut.rindex("<section", 0, image):image]
                self.assertIn(html.escape(RESERVE_NUTRITION[langue]), section)

    def test_passages_entre_les_salles(self):  # une porte entre deux salles, la dernière mène au bureau
        attendu = ["section"] + ["passage", "section"] * 8 + ["bureau", "section", "section"]
        for langue in ACCUEIL:
            with self.subTest(langue=langue):
                brut = page_accueil(langue).brut
                fonctions = brut[brut.index('<div class="fonctions">'):brut.index('<section class="aussi">')]
                suite = re.findall(r'<(section) class="fonction|<div class="(passage(?: passage-au-bureau)?)"', fonctions)
                noms = ["section" if s else "bureau" if "bureau" in p else "passage" for s, p in suite]
                self.assertEqual(noms, attendu)
                bureau = fonctions.index("passage-au-bureau")
                self.assertEqual(re.search(r"ecrans/([\w-]+)", fonctions[bureau:]).group(1), "facturation")
                # Décor : masqué aux lecteurs d'écran, hors de l'ordre de tabulation.
                self.assertEqual(fonctions.count('<div class="passage'),
                                 len(re.findall(r'<div class="passage[^"]*" aria-hidden="true"><svg [^>]*focusable="false">',
                                                fonctions)))

    def test_animations_au_defilement_facultatives(self):
        css = (RACINE / "style.css").read_text(encoding="utf-8")
        debut = css.index("@media (prefers-reduced-motion: no-preference) {")
        bloc = css[debut:css.index("\n}\n", debut)]
        self.assertIn("@supports (animation-timeline: view())", bloc)
        self.assertNotIn("animation-timeline", css.replace(bloc, "").replace("@supports (animation-timeline", ""))
        for nom in ("porte", "marche", "marche-au-bureau", "installe"):
            with self.subTest(animation=nom):
                self.assertRegex(bloc, rf"animation(?:-name)?: {nom}(?![\w-])")
                # Seulement un déplacement : le contenu reste lisible à tout moment (ni opacité, ni masquage).
                etapes = re.search(rf"@keyframes {nom} \{{(.*)\}}", css).group(1)
                self.assertEqual(set(re.findall(r"([\w-]+):", etapes)), {"transform"})

    def test_autres_fonctions(self):
        for langue, titre in AUSSI.items():
            with self.subTest(langue=langue):
                brut = page_accueil(langue).brut
                section = re.search(r'<section class="aussi">(.*?)</section>', brut).group(1)
                self.assertIn(f"<h2>{html.escape(titre)}</h2>", section)
                self.assertEqual(section.count("<li>"), 6)

    def test_textes_interdits_sur_l_accueil(self):  # RG9
        for langue in ACCUEIL:
            with self.subTest(langue=langue):
                self.assertEqual(textes_interdits(langue, page_accueil(langue)), [], f"accueil {langue}")

    def test_textes_interdits_reconnus(self):  # RG9 : refus, en fin de titre, en début de texte, en texte alternatif
        gabarits = ("<h2>{}</h2><p>Texte</p>", "<h2>Titre</h2><p>{}</p>", '<img src="/a.webp" alt="{}">')
        with tempfile.TemporaryDirectory() as dossier:
            fichier = Path(dossier) / "page.html"
            for langue, texte in INTERDITS + PERMIS:
                for gabarit in gabarits:
                    with self.subTest(langue=langue, texte=texte, gabarit=gabarit):
                        fichier.write_text(gabarit.format(html.escape(texte)), encoding="utf-8")
                        self.assertEqual(bool(textes_interdits(langue, Page(fichier))), (langue, texte) in INTERDITS)

    def test_captures_sans_metadonnees(self):  # RG11
        for capture in sorted(CAPTURES):
            with self.subTest(capture=capture):
                blocs = blocs_webp(RACINE / capture)
                self.assertTrue(blocs)
                self.assertEqual(set(blocs) & {"EXIF", "XMP"}, set())


if __name__ == "__main__":
    unittest.main()
