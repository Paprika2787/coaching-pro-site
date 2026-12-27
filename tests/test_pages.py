"""Contrôles du HTML généré par build.py (lancés par scripts/verifier-pages.sh).

Les chemins et les textes attendus sont écrits ici, indépendamment de build.py : les
chemins sont des URL saisies dans App Store Connect (barre finale : Pages redirige sans elle), et les libellés viennent du
catalogue de l'app (Localizable.xcstrings, dépôt privé). Bibliothèque standard seulement.
Les commentaires RG renvoient à la carte 486 « Pages publiques : politique, assistance et
mentions en ligne ».
"""
import hashlib
import os
import re
import subprocess
import tomllib
import unittest
from html.parser import HTMLParser
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
LANGUES = ("fr", "en", "es")

CHEMINS = {
    "support": {"fr": "/assistance/", "en": "/en/support/", "es": "/es/soporte/"},
    "privacy-policy": {"fr": "/confidentialite/"},
    "legal-notice": {"fr": "/mentions-legales/"},
}
# [legal] contact de coaching-pro (profil du dépôt privé) : celui de l'app et de sa politique.
CONTACT = "tdzrk@proton.me"
# Libellés de l'app (Localizable.xcstrings) : onglet, ligne, groupe, puis les deux lignes de menu.
LIBELLES_APP = {
    "fr": ("Profil", "Paramètres", "Confidentialité &amp; données personnelles",
           "Exporter mes données (portabilité)", "Supprimer mon compte"),
    "en": ("Profile", "Settings", "Privacy &amp; personal data",
           "Export my data (portability)", "Delete my account"),
    "es": ("Perfil", "Ajustes", "Privacidad y datos personales",
           "Exportar mis datos (portabilidad)", "Eliminar mi cuenta"),
}
# Rubrique de l'assistance qui lie les textes légaux (src/support-*.md).
TEXTES_LEGAUX = {"fr": "Textes légaux", "en": "Legal documents", "es": "Documentos legales"}
# Délai de la politique (« Délai de réponse : 1 mois maximum (Art. 12 RGPD) »).
DELAI = {"fr": "1 mois maximum", "en": "1 month at most", "es": "1 mes como máximo"}
# LegalFrenchOnlyBanner de l'app (Localizable.xcstrings).
FRANCAIS_SEULEMENT = {
    "en": "This legal document is available in French only. An official translation will be "
          "published after legal review.",
    "es": "Este documento legal está disponible solo en francés. Se publicará una traducción "
          "oficial tras la revisión jurídica.",
}
SOURCE_HEBERGEUR = "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement"
# Politique de l'app (RG3) : DocumentVersion.privacyPolicy et sa date d'effet (UserConsent.swift), puis les
# rubriques de LegalDocument.privacyPolicy, numérotées comme dans l'app. Le texte entier se compare avec
# scripts/comparer-politique.py, qui lit les fichiers de l'app dans son checkout (dépôt privé).
POLITIQUE_VERSION = "Version 1.10.0 · Entrée en vigueur le 25 décembre 2026"
RUBRIQUES_POLITIQUE = (
    "Qui est responsable de vos données ?",
    "Pourquoi collectons-nous vos données ?",
    "Quelles données sont collectées ?",
    "Combien de temps conservons-nous vos données ?",
    "Avec qui sont partagées vos données ?",
    "Transferts hors de l'UE",
    "Quels sont vos droits ?",
    "Comment nous contacter ?",
    "Réclamation auprès de la CNIL",
)
# Accueil de présentation, une page par langue (RG8).
ACCUEIL = {"fr": "/", "en": "/en/", "es": "/es/"}
# Photos d'Unsplash déjà utilisées par l'app (design/photo-credits.md de l'app) : photographe et page.
PHOTOS = {
    "assets/photos/saut-ecart.jpg": ("Luke Aguaita", "https://unsplash.com/photos/SsEVyFwqups"),
    "assets/photos/montees-genoux.jpg": ("Julia Rekamie", "https://unsplash.com/photos/2aHSA17X17c"),
    "assets/photos/squat-kettlebell.jpg": ("Meagan Stone", "https://unsplash.com/photos/r951FqxHTao"),
}
# Captures de l'app (instantanés de ses tests) et icône de l'app. Aucune autre image n'est publiée :
# en particulier aucune photo du kit SportScape, dont la licence interdit de redistribuer les fichiers.
CAPTURES = {"assets/ecrans/programme-seances.webp", "assets/ecrans/programmes.webp",
            "assets/ecrans/exercices.webp", "assets/ecrans/programmes-client.webp",
            "assets/ecrans/facturation.webp", "assets/ecrans/statistiques.webp",
            "assets/ecrans/clients.webp", "assets/ecrans/seance-guidee.webp",
            "assets/ecrans/carte-joueur.webp", "assets/ecrans/running.webp",
            "assets/ecrans/nutrition.webp", "assets/ecrans/montre-agenda.webp",
            "assets/ecrans/montre-seance.webp"}
# Vidéo de présentation (carte 537) : un fichier et une affiche (image de la vidéo) par format.
VIDEOS = {"assets/video/presentation-16-9.mp4", "assets/video/presentation-9-16.mp4"}
AFFICHES = {"assets/video/presentation-16-9.webp", "assets/video/presentation-9-16.webp"}
ICONES = {"favicon.png", "assets/icone.png"}
POLICE = {"assets/fonts/manrope.ttf", "assets/fonts/OFL.txt"}
# Empreinte SHA-256 de chaque image et vidéo publiée (sans métadonnées) : une image remplacée sous le même nom,
# par exemple une photo du kit renommée, fait échouer test_images_publiees.
EMPREINTES = {
    "assets/photos/montees-genoux.jpg": "a5551b6fc2591655791b1500b976c2a6eba1c951e6f6ce40138f3b83e0e24a1b",
    "assets/photos/saut-ecart.jpg": "3171c07534b99f2a8282426a1ce555dff5196674bbebf0179481419b739583d4",
    "assets/photos/squat-kettlebell.jpg": "80baec5162f54de3fdc5f8e3b2e184e4bf979375561a8237c7ead44213bf902c",
    "assets/ecrans/exercices.webp": "ca657bc4f97421432be22f60c6d7f9ee72e7180c8dab40c89e782d03132a3bed",
    "assets/ecrans/facturation.webp": "cddbc513a1ff3a011d6fae94615b702ee7548dacfbd597815b2a7022d126b41a",
    "assets/ecrans/programme-seances.webp": "a33ba4d4b6f4f08b3a3b875ead638447f517bb5f332937e5640410a534494568",
    "assets/ecrans/programmes-client.webp": "71e890dd2253d5e2a2b4ee1644ec05ad261449f149b8e5e83e6c4d968127843b",
    "assets/ecrans/programmes.webp": "bcc87d845f0ebded344b39d076b73af509e20add94262d9b4080f83c2d4ed8e2",
    "assets/ecrans/statistiques.webp": "b5a2e527513b9a909dc9defcf2c7e4125283272295a6e52b8b10895674d0b221",
    "assets/ecrans/carte-joueur.webp": "cc1f0a03e20c27426a8ad617abcb399b5eb3e1cbe5ba0c4666ea6b2976246c0a",
    "assets/ecrans/clients.webp": "228a7427cee01fe5b98717b17de9ddbb8066d6556c8e4e40ab25685d8ef6abc1",
    "assets/ecrans/montre-agenda.webp": "0079b5aa072977b76c5bae361a1a41c3f19e8c44b6d0f5279a3b5d077066605e",
    "assets/ecrans/montre-seance.webp": "904a1140d7b513673a6c2236b44b200b4e9670c72e90f732f88ef82c1df9d89c",
    "assets/ecrans/nutrition.webp": "b2a0e916e7893efb31a1d3c4b0541d421cad039a17427ffa4feafe31b8f22a2b",
    "assets/ecrans/running.webp": "1b7dbea97f7ca875923471d1b86299926fe5fba8b797b23b61ff945f90e904eb",
    "assets/ecrans/seance-guidee.webp": "52e6673060bd32b99d133038e0ca8b7711d8b6e58e9d207eb7652f9cb7b81ab2",
    "assets/video/presentation-16-9.mp4": "bc95756fe58eb147a29fc2bfdae56b63b6e829eb3d743cf97bd6a6e6573b1508",
    "assets/video/presentation-16-9.webp": "6b520041764a70a721383dc7ecc10d0bb175f6f1227ab3b1ebef1646acba4330",
    "assets/video/presentation-9-16.mp4": "a543c2b44503047635126c774a942821817529790497f99b75be0f6c9b94c4a8",
    "assets/video/presentation-9-16.webp": "8f5ba2ce2a6556ad330ac678daa40a8dc683a0d5e2d0a0044c3b62e151d0ffcd",
    "favicon.png": "51ac4f08d84563ecd38ede232f242d7396a7aafef9e6023ac1a953db3c8e77f9",
    "assets/icone.png": "8981563f48db4fd3c796f727e2e1a2deec0480759d72e2a2ab5abe86882ca2f7",
}
# Accroche de chaque accueil, dans sa langue (src/home.toml).
ACCROCHES = {
    "fr": "Coachez vos clients, séance après séance.",
    "en": "Coach your clients, one session at a time.",
    "es": "Entrene a sus clientes, sesión tras sesión.",
}


class Page(HTMLParser):
    """Langue, titre, liens, pied de page, sélecteur de langue, ressources et texte d'une page."""

    def __init__(self, chemin: Path):
        super().__init__()
        self.langue, self.titre, self.liens, self.pied, self.selecteur = None, "", [], [], []
        self.pied_hreflang, self.ressources, self.balises, self.paragraphes_langue = [], [], set(), {}
        self.images = []
        self._dans = {"title": False, "footer": False, "header": False}
        self._texte, self._p_langue = [], None
        self.brut = chemin.read_text(encoding="utf-8")
        self.feed(self.brut)
        self.texte = re.sub(r"\s+", " ", "".join(self._texte))
        # Blocs séparés par une espace : un mot en fin de titre ne se colle pas au texte qui suit.
        self.texte_separe = re.sub(r"\s+", " ", " ".join(self._texte))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.balises.add(tag)
        if tag == "html":
            self.langue = a.get("lang")
        if tag in self._dans:
            self._dans[tag] = True
        if tag == "a" and "href" in a:
            self.liens.append(a["href"])
            if self._dans["footer"]:
                self.pied.append(a["href"])
                self.pied_hreflang.append(a.get("hreflang"))
            if self._dans["header"] and "hreflang" in a:
                self.selecteur.append((a["href"], a["hreflang"], a.get("aria-current")))
        for attribut in ("src", "srcset", "data", "poster"):
            if attribut in a:
                self.ressources.append(a[attribut])
        if tag == "img":
            self.images.append((a.get("src"), a.get("alt"), self._dans["header"]))
        if tag == "link" and "href" in a:
            self.ressources.append(a["href"])
        if tag == "p" and "lang" in a:
            self._p_langue = a["lang"]
            self.paragraphes_langue[self._p_langue] = ""

    def handle_endtag(self, tag):
        if tag in self._dans:
            self._dans[tag] = False
        if tag == "p":
            self._p_langue = None

    def handle_data(self, data):
        if self._dans["title"]:
            self.titre += data
        if self._p_langue:
            self.paragraphes_langue[self._p_langue] += data
        self._texte.append(data)

    def rubrique(self, titre: str) -> str:
        """HTML brut de la rubrique <h2> nommée, jusqu'au <h2> suivant ou à la fin du contenu."""
        debut = self.brut.index(f"<h2>{titre}</h2>")
        fin = min(i for i in (self.brut.find("<h2>", debut + 1), self.brut.find("</main>", debut))
                  if i != -1)
        return self.brut[debut:fin]


def fichier(url: str) -> Path:
    return RACINE / url.strip("/") / "index.html" if url.strip("/") else RACINE / "index.html"


def page(sorte: str, langue: str) -> Page:
    return Page(fichier(CHEMINS[sorte][langue]))


def page_accueil(langue: str) -> Page:
    return Page(fichier(ACCUEIL[langue]))


def legal() -> dict:
    return tomllib.loads((RACINE / ".socle/projet.toml").read_text(encoding="utf-8"))["legal"]


def exclusions_jekyll() -> set[str]:
    """Entrées de la clé exclude de _config.yml (commentaires ignorés, jusqu'à la clé suivante)."""
    entrees, dans_exclude = set(), False
    for ligne in (RACINE / "_config.yml").read_text(encoding="utf-8").splitlines():
        if ligne.lstrip().startswith("#") or not ligne.strip():
            continue
        if not ligne.startswith(" "):
            dans_exclude = ligne.split("#")[0].strip() == "exclude:"
        elif dans_exclude and ligne.startswith("  - "):
            entrees.add(ligne[4:].split("#")[0].strip())
    return entrees


def toutes_les_pages():
    """(langue de la page, Page) pour les trois accueils, la 404 et chaque page de CHEMINS."""
    for langue, url in ACCUEIL.items():
        yield langue, Page(fichier(url))
    yield "fr", Page(RACINE / "404.html")
    for sorte, langues in CHEMINS.items():
        for langue in langues:
            yield langue, page(sorte, langue)


def pied_attendu(langue: str) -> list[str]:
    """Une page par sorte : dans la langue de la page si elle existe, sinon en français."""
    return [chemins.get(langue, chemins["fr"]) for chemins in CHEMINS.values()]


class TestAccueil(unittest.TestCase):
    def test_accueil_lie_toutes_les_pages(self):
        for langue, url in ACCUEIL.items():
            with self.subTest(langue=langue):
                liens = set(page_accueil(langue).liens)
                attendus = {chemins.get(langue, chemins["fr"]) for chemins in CHEMINS.values()}
                attendus |= set(ACCUEIL.values())
                self.assertLessEqual(attendus, liens, sorted(attendus - liens))

    def test_titres(self):
        self.assertEqual(Page(RACINE / "404.html").titre, "Page introuvable · Coaching Pro")
        for langue, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertIn("Coaching Pro", p.titre)
                self.assertEqual(p.langue, langue)

    def test_presentation_dans_les_trois_langues(self):  # RG8
        for langue in ACCUEIL:
            p = page_accueil(langue)
            with self.subTest(langue=langue):
                self.assertEqual(p.langue, langue)
                self.assertIn(f"<h1>{ACCROCHES[langue]}</h1>", p.brut)
                self.assertEqual(p.selecteur, [(url, l, "page" if l == langue else None)
                                               for l, url in ACCUEIL.items()])
                contenu = [(src, alt) for src, alt, en_tete in p.images if not en_tete]
                self.assertEqual({src.lstrip("/") for src, _ in contenu}, set(PHOTOS) | CAPTURES)
                for src, alt in contenu:
                    self.assertTrue(alt and alt.strip(), f"texte alternatif vide : {src}")
                # Captures en français : les pages en anglais et en espagnol le disent dans le texte alternatif.
                if langue != "fr":
                    for src, alt in contenu:
                        if src.lstrip("/") in CAPTURES:
                            self.assertIn({"en": "in French", "es": "en francés"}[langue], alt)

    def test_credits_des_photos(self):  # RG8
        mentions = page("legal-notice", "fr")
        credits = mentions.rubrique("Crédits")
        for photo, (auteur, url) in PHOTOS.items():
            with self.subTest(photo=photo):
                self.assertTrue((RACINE / photo).is_file())
                self.assertIn(auteur, credits)
                self.assertIn(f'href="{url}"', credits)
        self.assertIn('href="https://unsplash.com/license"', credits)
        # Photos visibles dans les captures et la vidéo : pompes et tractions (Unsplash), kit SportScape.
        self.assertIn("Captures d'écran et vidéo de présentation", credits)
        self.assertIn("Vitaly Gariev", credits)
        self.assertIn('href="https://unsplash.com/photos/JLhZ0kvpMx4"', credits)
        self.assertIn('href="https://unsplash.com/photos/f6gAtE-UR-Y"', credits)
        self.assertIn("Pixlayer", credits)
        self.assertIn('href="/assets/fonts/OFL.txt"', credits)


class TestGabarit(unittest.TestCase):
    def test_pied_de_page(self):  # RG6
        for langue, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertEqual(p.pied, pied_attendu(langue))
                # Lien d'une page anglaise ou espagnole vers une page en français seulement.
                attendus = [None if url in CHEMINS["support"].values() or langue == "fr" else "fr"
                            for url in p.pied]
                self.assertEqual(p.pied_hreflang, attendus)

    def test_aucune_ressource_tierce(self):  # RG6
        for _, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertNotIn("script", p.balises)
                self.assertNotIn("iframe", p.balises)
                self.assertNotRegex(p.brut, r"\sstyle=|<style")
                self.assertIn("/style.css", p.ressources)
                for ressource in p.ressources:
                    # Servie par le site : chemin local, jamais un autre domaine (ni //hôte).
                    self.assertRegex(ressource, r"^/[^/]")
                    self.assertTrue((RACINE / ressource.lstrip("/")).is_file(), ressource)
        css = (RACINE / "style.css").read_text(encoding="utf-8")
        self.assertNotIn("@import", css)
        for url in re.findall(r"url\(([^)]*)\)", css):
            with self.subTest(url=url):
                chemin = url.strip("\"' ")
                self.assertRegex(chemin, r"^/[^/]")
                self.assertTrue((RACINE / chemin.lstrip("/")).is_file(), chemin)

    def test_images_publiees(self):  # RG8 : fichier du kit publié
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        fichiers = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RACINE, env=env,
                                  check=True, capture_output=True, text=True).stdout.split()
        images = {f for f in fichiers
                  if re.search(r"\.(png|jpe?g|webp|gif|svg|avif|heic|mp4|mov|m4v|webm)$", f, re.IGNORECASE)}
        permises = set(PHOTOS) | CAPTURES | ICONES | VIDEOS | AFFICHES
        self.assertEqual(images - permises, set(),
                         "image ou vidéo publiée hors des photos créditées, des captures, de la vidéo et des icônes")
        self.assertEqual(permises - images, set())
        self.assertEqual(set(EMPREINTES), permises)
        for image, empreinte in EMPREINTES.items():
            with self.subTest(image=image):
                self.assertEqual(hashlib.sha256((RACINE / image).read_bytes()).hexdigest(), empreinte,
                                 f"image remplacée : {image}")

    def test_seule_adresse_email(self):  # RG4 : contact absent ou différent du profil
        self.assertEqual(legal()["contact"], CONTACT)
        adresses = set()
        for _, p in toutes_les_pages():
            adresses |= set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", p.brut))
        self.assertEqual(adresses, {CONTACT})

    def test_aucun_marqueur_restant(self):
        # Marqueurs remplacés par build.py, et repères de travail [[…]] (valeur à fournir) jamais publiés.
        for _, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertNotRegex(p.brut, r"\{(?:editeur|hebergeur|contact)\}|\[\[|\*\*")

    def test_publication_limitee_au_site(self):
        # GitHub Pages (Jekyll) ne publie que le site : sources, outils et notes exclus par _config.yml,
        # sinon README.md et src/*.md deviendraient des pages (marqueurs non remplacés).
        exclus = exclusions_jekyll()
        self.assertEqual(exclus, {"src/", "tests/", "scripts/", "build.py", "README.md", "CLAUDE.md"})
        self.assertFalse((RACINE / ".nojekyll").exists())
        site = {"index.html", "en/index.html", "es/index.html", "404.html", "style.css", "CNAME"}
        site |= {url.strip("/") + "/index.html" for chemins in CHEMINS.values() for url in chemins.values()}
        site |= set(PHOTOS) | CAPTURES | ICONES | POLICE | VIDEOS | AFFICHES
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        suivis = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=RACINE, env=env,
                                check=True, capture_output=True, text=True).stdout.split()
        publies = [f for f in suivis
                   if f not in site and not f.startswith((".", "_"))
                   and not any(f == e or (e.endswith("/") and f.startswith(e)) for e in exclus)]
        self.assertEqual(publies, [], "fichiers publiés sur coachingproapp.com sans faire partie du site")

    def test_domaine(self):  # RG2
        self.assertEqual((RACINE / "CNAME").read_text(encoding="utf-8"), "coachingproapp.com\n")


class TestAssistance(unittest.TestCase):
    def test_assistance_complete(self):  # RG4
        for langue in LANGUES:
            p = page("support", langue)
            with self.subTest(langue=langue):
                self.assertIn(f"mailto:{CONTACT}", p.liens)
                self.assertIn(DELAI[langue], p.texte)
                onglet, ligne, groupe, exporter, supprimer = LIBELLES_APP[langue]
                for libelle in (onglet, ligne, groupe, exporter, supprimer):
                    self.assertIn(f"<strong>{libelle}</strong>", p.brut)
                # Un chemin par demande : export puis suppression, même chemin pour les deux rôles.
                self.assertEqual(p.brut.count(f"<strong>{groupe}</strong>"), 2)
                # Liens de la rubrique elle-même : le pied de page lie déjà ces pages sur tout le site.
                textes_legaux = p.rubrique(TEXTES_LEGAUX[langue])
                self.assertIn('href="/confidentialite/"', textes_legaux)
                self.assertIn('href="/mentions-legales/"', textes_legaux)

    def test_selecteur_langue(self):  # RG7
        for langue in LANGUES:
            with self.subTest(langue=langue):
                attendus = [(CHEMINS["support"][l], l, "page" if l == langue else None)
                            for l in LANGUES]
                self.assertEqual(page("support", langue).selecteur, attendus)


class TestPolitique(unittest.TestCase):
    def test_version_et_date(self):  # RG3
        p = page("privacy-policy", "fr")
        self.assertEqual(p.titre, "Politique de confidentialité · Coaching Pro")
        self.assertIn(f"<h1>Politique de confidentialité</h1>\n<p>{POLITIQUE_VERSION}</p>", p.brut)

    def test_rubriques_dans_l_ordre_de_l_app(self):  # RG3
        p = page("privacy-policy", "fr")
        self.assertEqual(re.findall(r"<h2>(.*?)</h2>", p.brut),
                         [f"{i}. {titre}" for i, titre in enumerate(RUBRIQUES_POLITIQUE, start=1)])

    def test_meme_delai_et_contact_que_l_assistance(self):  # RG4 : délai promis par la politique
        texte = page("privacy-policy", "fr").texte
        self.assertIn(f"Délai de réponse : {DELAI['fr']} (Art. 12 RGPD)", texte)
        self.assertIn(f"Email : {CONTACT}", texte)


class TestMentionsLegales(unittest.TestCase):
    def test_mentions_legales(self):  # RG5
        p = page("legal-notice", "fr")
        editeur = p.rubrique("Éditeur")
        for attendu in ("Daclinat Patrick EI", "Forme juridique : entreprise individuelle",
                        "Adresse : 49, avenue Jean Jaurès, 94250 Gentilly, France",
                        "Téléphone : +33 6 08 57 10 85",
                        f'Contact : <a href="mailto:{CONTACT}">{CONTACT}</a>',
                        "Numéro d'immatriculation : En cours d'immatriculation",
                        "Directeur de la publication : Daclinat Patrick"):
            self.assertIn(attendu, editeur)
        hebergeur = p.rubrique("Hébergeur du site")
        self.assertIn("GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis",
                      hebergeur)
        self.assertIn(SOURCE_HEBERGEUR, hebergeur)
        self.assertIn("GitHub Pages", hebergeur)

    def test_supabase_pas_hebergeur_du_site(self):  # RG5 : Supabase cité comme hébergeur du site
        p = page("legal-notice", "fr")
        self.assertNotIn("Supabase", p.rubrique("Hébergeur du site"))
        self.assertIn("Supabase Inc.", p.rubrique("Hébergement des données de l'application"))
        self.assertEqual(legal()["hebergeur"],
                         "GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107")

    def test_legal_profil_dans_page(self):  # RG5
        texte = page("legal-notice", "fr").texte
        for cle in ("editeur", "contact", "hebergeur"):
            with self.subTest(cle=cle):
                self.assertIn(legal()[cle], texte)


class TestPageIntrouvable(unittest.TestCase):
    def test_404_dans_les_trois_langues(self):
        p = Page(RACINE / "404.html")
        self.assertEqual(p.langue, "fr")
        self.assertEqual(set(p.paragraphes_langue), {"en", "es"})
        self.assertIn("Page not found", p.paragraphes_langue["en"])
        self.assertIn("Página no encontrada", p.paragraphes_langue["es"])
        for url in ACCUEIL.values():
            self.assertIn(url, p.liens)


class TestFrancaisSeulement(unittest.TestCase):
    def test_phrase_en_anglais_et_en_espagnol(self):  # RG7
        for sorte, chemins in CHEMINS.items():
            if set(chemins) != {"fr"}:
                continue
            p = page(sorte, "fr")
            with self.subTest(sorte=sorte):
                self.assertEqual(p.langue, "fr")
                self.assertEqual(p.paragraphes_langue, FRANCAIS_SEULEMENT)
                self.assertEqual(p.selecteur, [])

    def test_assistance_dans_les_trois_langues(self):  # RG7 : assistance en français seulement
        self.assertEqual(set(CHEMINS["support"]), set(LANGUES))
        for langue in LANGUES:
            with self.subTest(langue=langue):
                self.assertTrue(fichier(CHEMINS["support"][langue]).is_file())


if __name__ == "__main__":
    unittest.main()
