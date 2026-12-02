"""Contrôles du HTML généré par build.py (lancés par scripts/verifier-pages.sh).

Les chemins et les textes attendus sont écrits ici, indépendamment de build.py : les
chemins sont des URL saisies dans App Store Connect (barre finale : Pages redirige sans elle), et les libellés viennent du
catalogue de l'app (Localizable.xcstrings, dépôt privé). Bibliothèque standard seulement.
Les commentaires RG renvoient à la carte 486 « Pages publiques : politique, assistance et
mentions en ligne ».
"""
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


class Page(HTMLParser):
    """Langue, titre, liens, pied de page, sélecteur de langue, ressources et texte d'une page."""

    def __init__(self, chemin: Path):
        super().__init__()
        self.langue, self.titre, self.liens, self.pied, self.selecteur = None, "", [], [], []
        self.pied_hreflang, self.ressources, self.balises, self.paragraphes_langue = [], [], set(), {}
        self._dans = {"title": False, "footer": False, "header": False}
        self._texte, self._p_langue = [], None
        self.brut = chemin.read_text(encoding="utf-8")
        self.feed(self.brut)
        self.texte = re.sub(r"\s+", " ", "".join(self._texte))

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
    return RACINE / url.strip("/") / "index.html"


def page(sorte: str, langue: str) -> Page:
    return Page(fichier(CHEMINS[sorte][langue]))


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
    """(langue de la page, Page) pour l'accueil, la 404 et chaque page de CHEMINS."""
    yield "fr", Page(RACINE / "index.html")
    yield "fr", Page(RACINE / "404.html")
    for sorte, langues in CHEMINS.items():
        for langue in langues:
            yield langue, page(sorte, langue)


def pied_attendu(langue: str) -> list[str]:
    """Une page par sorte : dans la langue de la page si elle existe, sinon en français."""
    return [chemins.get(langue, chemins["fr"]) for chemins in CHEMINS.values()]


class TestAccueil(unittest.TestCase):
    def test_accueil_lie_toutes_les_pages(self):
        liens = set(Page(RACINE / "index.html").liens)
        attendus = {url for chemins in CHEMINS.values() for url in chemins.values()}
        self.assertEqual(len(attendus), 4)
        self.assertLessEqual(attendus, liens, sorted(attendus - liens))

    def test_titres(self):
        self.assertEqual(Page(RACINE / "index.html").titre, "Coaching Pro")
        self.assertEqual(Page(RACINE / "404.html").titre, "Page introuvable · Coaching Pro")
        for langue, p in toutes_les_pages():
            with self.subTest(titre=p.titre):
                self.assertTrue(p.titre.endswith("Coaching Pro"))
                self.assertEqual(p.langue, langue)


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
                self.assertNotIn("img", p.balises)
                self.assertEqual(p.ressources, ["/style.css"])
                self.assertNotRegex(p.brut, r"\sstyle=|<style")
        css = (RACINE / "style.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"url\(|@import|@font-face")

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
        site = {"index.html", "404.html", "style.css", "CNAME"}
        site |= {url.strip("/") + "/index.html" for chemins in CHEMINS.values() for url in chemins.values()}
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
                self.assertIn("/mentions-legales/", p.liens)

    def test_selecteur_langue(self):  # RG7
        for langue in LANGUES:
            with self.subTest(langue=langue):
                attendus = [(CHEMINS["support"][l], l, "page" if l == langue else None)
                            for l in LANGUES]
                self.assertEqual(page("support", langue).selecteur, attendus)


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
