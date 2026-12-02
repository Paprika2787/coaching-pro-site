"""Cas de scripts/comparer-politique.py (RG3), sur une politique et une page fictives.

La politique de l'app (dépôt privé) n'entre pas dans ce dépôt public : chaque test écrit dans un dossier
temporaire un petit fichier Swift de même forme, la version et la page qui leur correspondent, y provoque
un écart, puis lance le script.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

POLITIQUE = '''//
//  Fichier fictif : "une chaîne dans un commentaire" n'est pas un texte.
//
extension LegalDocument {
    static let privacyPolicy = LegalDocument(
        introduction: "Introduction de la politique.",
        sections: sections,
        notes: [
            "Première note.",
            "Seconde note.",
        ]
    )

    private static let sections: [LegalSection] = [
        LegalSection(title: "Responsable", blocks: [
            .paragraph("**Éditeur**, responsable du traitement."),
            .bullets([
                "Adresse : 1 rue de l'Exemple",
                "Le mot \\"exemple\\" entre guillemets",
            ]),
        ]),
        LegalSection(title: "Durées", blocks: [
            .subheading("Comptes & accès"),
            .definition(term: "Compte actif", detail: "Tant qu'il est actif"),
            .definition(term: "Droit d'accès", detail: "Consulter vos données", icon: .show),
        ]),
    ]
}
'''
CONSENTEMENT = '''enum DocumentVersion {
    static let terms = "9.9"
    static let privacyPolicy = "2.0.0"
    static let privacyPolicyEffectiveDate = "2027-03-01"
}
'''
PAGE = '''<!doctype html>
<html lang="fr"><body><header>Coaching Pro</header>
<main>
<p class="langue" lang="en">This legal document is available in French only.</p>
<h1>Politique de confidentialité</h1>
<p>Version 2.0.0 · Entrée en vigueur le 1 mars 2027</p>
<p>Introduction de la politique.</p>
<h2>1. Responsable</h2>
<p><strong>Éditeur</strong>, responsable du traitement.</p>
<ul><li>Adresse : 1 rue de l'Exemple</li><li>Le mot "exemple" entre guillemets</li></ul>
<h2>2. Durées</h2>
<h3>Comptes &amp; accès</h3>
<dl><dt>Compte actif</dt><dd>Tant qu'il est actif</dd><dt>Droit d'accès</dt><dd>Consulter vos données</dd></dl>
<hr>
<p>Première note.</p>
<p>Seconde note.</p>
</main>
<footer class="pied">Mentions légales</footer>
</body></html>
'''


class TestComparerPolitique(unittest.TestCase):
    def lancer(self, page: str = PAGE, politique: str = POLITIQUE,
               consentement: str = CONSENTEMENT) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as dossier:
            fichiers = {"politique.swift": politique, "consentement.swift": consentement, "page.html": page}
            for nom, contenu in fichiers.items():
                (Path(dossier) / nom).write_text(contenu, encoding="utf-8")
            return subprocess.run(
                ["python3", "-I", "-B", "scripts/comparer-politique.py", f"{dossier}/politique.swift",
                 f"{dossier}/consentement.swift", "--page", f"{dossier}/page.html"],
                cwd=RACINE, capture_output=True, text=True)

    def modifier(self, avant: str, apres: str) -> str:
        self.assertEqual(PAGE.count(avant), 1, avant)
        return PAGE.replace(avant, apres)

    def test_page_identique(self):  # RG3 : politique publiée identique à l'app
        resultat = self.lancer()
        self.assertEqual(resultat.returncode, 0, resultat.stderr)
        self.assertIn("version 2.0.0, en vigueur le 1 mars 2027, 13 textes dans le même ordre", resultat.stdout)

    def test_phrase_modifiee(self):  # RG3 : écart de texte
        resultat = self.lancer(self.modifier("Tant qu'il est actif", "Tant qu'il reste actif"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("phrase de l'app absente de la page, ou hors de sa place : « Tant qu'il est actif »",
                      resultat.stderr)
        self.assertIn("texte de la page absent de l'app, avant « Droit d'accès » : « Tant qu'il reste actif »",
                      resultat.stderr)

    def test_phrase_ajoutee(self):  # RG3 : écart de texte
        resultat = self.lancer(self.modifier("<h2>1. Responsable</h2>",
                                             "<p>Phrase en plus.</p>\n<h2>1. Responsable</h2>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("texte de la page absent de l'app, avant « 1. Responsable » : « Phrase en plus. »",
                      resultat.stderr)

    def test_phrase_ajoutee_a_la_fin(self):  # RG3 : écart de texte
        resultat = self.lancer(self.modifier("<p>Seconde note.</p>", "<p>Seconde note.</p>\n<p>Ajout.</p>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("après la dernière phrase : « Ajout. »", resultat.stderr)

    def test_ordre_different(self):  # RG3 : section en écart
        resultat = self.lancer(self.modifier("<p>Première note.</p>\n<p>Seconde note.</p>",
                                             "<p>Seconde note.</p>\n<p>Première note.</p>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("hors de sa place : « Seconde note. »", resultat.stderr)

    def test_rubrique_sans_numero(self):  # RG3 : rubriques numérotées comme dans l'app
        resultat = self.lancer(self.modifier("<h2>2. Durées</h2>", "<h2>Durées</h2>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("« 2. Durées »", resultat.stderr)

    def test_version_ancienne(self):  # RG3 : écart de version
        resultat = self.lancer(self.modifier("Version 2.0.0", "Version 1.9.0"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("absent de la page : « Version 2.0.0 »", resultat.stderr)

    def test_date_differente(self):  # RG3 : écart de date d'effet
        resultat = self.lancer(self.modifier("le 1 mars 2027", "le 1 février 2027"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("absent de la page : « Entrée en vigueur le 1 mars 2027 »", resultat.stderr)

    def test_gras_perdu(self):  # RG3 : même texte, mise en forme de l'app
        resultat = self.lancer(self.modifier("<strong>Éditeur</strong>", "Éditeur"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("gras de l'app absent de la page : « Éditeur »", resultat.stderr)

    def test_gras_en_trop(self):  # RG3 : même texte, mise en forme de l'app
        resultat = self.lancer(self.modifier("<p>Introduction de la politique.</p>",
                                             "<p><strong>Introduction</strong> de la politique.</p>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("gras de la page absent de l'app : « Introduction »", resultat.stderr)

    def test_liste_devenue_paragraphe(self):  # RG3 : section en écart (puces collées en un paragraphe)
        resultat = self.lancer(self.modifier(
            "<ul><li>Adresse : 1 rue de l'Exemple</li><li>Le mot \"exemple\" entre guillemets</li></ul>",
            "<p>Adresse : 1 rue de l'Exemple Le mot \"exemple\" entre guillemets</p>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("n'est pas seule dans son bloc sur la page (<li> dans l'app) : "
                      "« Adresse : 1 rue de l'Exemple »", resultat.stderr)

    def test_intertitre_devenu_paragraphe(self):  # RG3 : section en écart
        resultat = self.lancer(self.modifier("<h3>Comptes &amp; accès</h3>", "<p>Comptes &amp; accès</p>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("sorte de bloc différente : <p> sur la page, <h3> dans l'app : « Comptes & accès »",
                      resultat.stderr)

    def test_version_plus_longue_sur_la_page(self):  # RG3 : écart de version
        resultat = self.lancer(consentement=CONSENTEMENT.replace('"2.0.0"', '"2.0"'))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("absent de la page : « Version 2.0 »", resultat.stderr)

    def test_espace_insecable_ecrite_en_unicode(self):  # \u{00A0} dans le code, espace sur la page
        resultat = self.lancer(politique=POLITIQUE.replace("Adresse : 1", "Adresse\\u{00A0}: 1"))
        self.assertEqual(resultat.returncode, 0, resultat.stderr)

    def test_paragraphe_avant_le_titre(self):  # RG3 : texte de la page absent de l'app
        resultat = self.lancer(self.modifier("<h1>Politique de confidentialité</h1>",
                                             "<p>Annonce.</p>\n<h1>Politique de confidentialité</h1>"))
        self.assertEqual(resultat.returncode, 1)
        self.assertIn("bloc de la page absent de l'app, avant l'introduction : <p> « Annonce. »",
                      resultat.stderr)

    def test_politique_illisible(self):  # structure changée dans l'app : script à adapter
        resultat = self.lancer(politique=POLITIQUE.replace("introduction:", "intro:"))
        self.assertEqual(resultat.returncode, 2)
        self.assertIn("lecture impossible", resultat.stderr)

    def test_interpolation_refusee(self):
        resultat = self.lancer(politique=POLITIQUE.replace("Tant qu'il est actif", "Tant que \\(etat)"))
        self.assertEqual(resultat.returncode, 2)
        self.assertIn("interpolation", resultat.stderr)

    def test_version_introuvable(self):
        resultat = self.lancer(consentement="enum DocumentVersion {}\n")
        self.assertEqual(resultat.returncode, 2)
        self.assertIn("DocumentVersion.privacyPolicy", resultat.stderr)


if __name__ == "__main__":
    unittest.main()
