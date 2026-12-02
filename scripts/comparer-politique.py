"""Compare la page /confidentialite/ du site à la politique de confidentialité de l'app (RG3, carte 486).

Usage, depuis la racine du site :
    python3 -I scripts/comparer-politique.py POLITIQUE.swift CONSENTEMENT.swift [--page FICHIER]

- POLITIQUE.swift : LegalDocument+PrivacyPolicy.swift de l'app (dépôt privé coaching-pro), tel qu'il est
  sur origin/main ;
- CONSENTEMENT.swift : UserConsent.swift de l'app (DocumentVersion.privacyPolicy et
  DocumentVersion.privacyPolicyEffectiveDate) ;
- FICHIER : la page générée, confidentialite/index.html par défaut.

Les fichiers de l'app se lisent dans son checkout, jamais copiés dans ce dépôt public.
Code 0 : la page affiche la même version, la même date d'effet et le même texte, phrase par phrase, dans le
même ordre, chaque texte dans la même sorte de bloc (paragraphe, puce, intertitre, terme, détail), avec les
mêmes passages en gras, dans le même ordre. Code 1 : chaque écart est nommé. Code 2 : un fichier ne se lit
pas comme prévu (structure de la politique changée dans l'app : ce script est à adapter).
Bibliothèque standard seulement.
"""
import argparse
import difflib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre")
# Balises qui séparent deux textes (une espace dans le texte mis à plat), et celles qui portent un texte.
BLOCS = {"p", "li", "ul", "ol", "h1", "h2", "h3", "dl", "dt", "dd", "div", "section", "main", "hr", "br"}
FEUILLES = {"p", "li", "h1", "h2", "h3", "dt", "dd"}
# Titre de la politique dans l'app (LegalDocumentKind.title).
TITRE = "Politique de confidentialité"
ECHAPPEMENTS = {"n": "\n", "t": "\t", "0": "\0", '"': '"', "'": "'", "\\": "\\"}
# Sorte de bloc de l'app (LegalBlock) -> balise de la page générée par build.py.
SORTES = (
    (r"\.paragraph\(\s*$", "p"),
    (r"\.subheading\(\s*$", "h3"),
    (r"\.bullets\(\s*\[\s*$", "li"),
    (r"\bterm:\s*$", "dt"),
    (r"\bdetail:\s*$", "dd"),
)


class FormatInattendu(Exception):
    pass


def ligne(source: str, position: int) -> int:
    return source.count("\n", 0, position) + 1


def chaines(source: str) -> list[tuple[int, int, str]]:
    """(début, fin, texte) de chaque chaîne littérale Swift, dans l'ordre, hors commentaires."""
    trouvees, i, n = [], 0, len(source)
    while i < n:
        if source.startswith("//", i):
            fin = source.find("\n", i)
            i = n if fin == -1 else fin
        elif source.startswith("/*", i):
            fin = source.find("*/", i)
            i = n if fin == -1 else fin + 2
        elif source[i] == '"':
            if source.startswith('"""', i):
                raise FormatInattendu(f"ligne {ligne(source, i)} : chaîne multiligne, non prise en charge")
            j, texte = i + 1, []
            while j < n and source[j] != '"':
                if source[j] == "\\":
                    suivant = source[j + 1] if j + 1 < n else ""
                    unicode = re.match(r"u\{([0-9a-fA-F]{1,8})\}", source[j + 1:j + 12])
                    if unicode:  # \u{00A0} : l'espace insécable s'écrit ainsi dans le code
                        texte.append(chr(int(unicode.group(1), 16)))
                        j += 1 + unicode.end()
                    elif suivant in ECHAPPEMENTS:
                        texte.append(ECHAPPEMENTS[suivant])
                        j += 2
                    else:
                        raise FormatInattendu(f"ligne {ligne(source, j)} : échappement \\{suivant} "
                                              "(interpolation ?), non pris en charge")
                elif source[j] == "\n":
                    raise FormatInattendu(f"ligne {ligne(source, i)} : chaîne non fermée")
                else:
                    texte.append(source[j])
                    j += 1
            if j >= n:
                raise FormatInattendu(f"ligne {ligne(source, i)} : chaîne non fermée")
            trouvees.append((i, j + 1, "".join(texte)))
            i = j + 1
        else:
            i += 1
    return trouvees


def textes_de_la_politique(source: str) -> list[tuple[str, str]]:
    """(balise, texte) dans l'ordre d'affichage de l'app : introduction, rubriques numérotées
    (« 1. Titre », puis leurs blocs), puis les mentions de bas de document."""
    introduction, rubriques, notes = [], [], []
    dans_notes, fin_precedente, numero, sorte = False, 0, 0, None
    for debut, fin, texte in chaines(source):
        code = source[fin_precedente:debut]  # code entre la chaîne précédente et celle-ci
        fin_precedente = fin
        if dans_notes and "]" in code:
            dans_notes = False
        if re.search(r"\bintroduction:\s*$", code):
            introduction.append(("p", texte))
        elif re.search(r"\bnotes:\s*\[\s*$", code):
            dans_notes = True
            notes.append(("p", texte))
        elif dans_notes:
            notes.append(("p", texte))
        elif re.search(r"\bLegalSection\(\s*title:\s*$", code):
            numero += 1  # l'app numérote ses rubriques : « 1. Titre »
            rubriques.append(("h2", f"{numero}. {texte}"))
            sorte = None
        elif not rubriques:
            raise FormatInattendu(f"ligne {ligne(source, debut)} : texte hors d'une rubrique")
        else:
            sorte = next((balise for motif, balise in SORTES if re.search(motif, code)),
                         "li" if sorte == "li" and re.fullmatch(r"\s*,\s*", code) else None)
            if sorte is None:
                raise FormatInattendu(f"ligne {ligne(source, debut)} : sorte de bloc inconnue")
            rubriques.append((sorte, texte))
    if len(introduction) != 1 or not rubriques or not notes:
        raise FormatInattendu("introduction, rubriques ou notes introuvables dans LegalDocument.privacyPolicy")
    return introduction + rubriques + notes


def version_et_date(source: str) -> tuple[str, str]:
    """(version, date d'effet en toutes lettres) de DocumentVersion, comme l'app l'affiche en français."""
    version = re.search(r'static let privacyPolicy\s*=\s*"([^"]+)"', source)
    date = re.search(r'static let privacyPolicyEffectiveDate\s*=\s*"(\d{4})-(\d{2})-(\d{2})"', source)
    if not version or not date:
        raise FormatInattendu("DocumentVersion.privacyPolicy ou privacyPolicyEffectiveDate introuvable")
    annee, mois, jour = date.groups()
    return version.group(1), f"{int(jour)} {MOIS[int(mois) - 1]} {annee}"


def espaces(texte: str) -> str:
    return re.sub(r"\s+", " ", texte).strip()


def sans_markdown(texte: str) -> str:
    return espaces(texte.replace("**", ""))


class Contenu(HTMLParser):
    """Dans le <main> de la page : le texte mis à plat (une espace entre deux blocs), les blocs
    (balise, texte, langue s'il y en a une) et les passages en gras, dans l'ordre."""

    def __init__(self, html: str):
        super().__init__()
        self._dans_main, self._ouverts, self._morceaux = False, [], []
        self.blocs, self.gras = [], []
        self.feed(html)
        self.texte = espaces("".join(self._morceaux))

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self._dans_main = True
        if not self._dans_main:
            return
        if tag in BLOCS:
            self._morceaux.append(" ")
        if tag in FEUILLES or tag == "strong":
            self._ouverts.append((tag, dict(attrs).get("lang"), []))

    def handle_endtag(self, tag):
        if self._dans_main and tag in BLOCS:
            self._morceaux.append(" ")
        if self._ouverts and self._ouverts[-1][0] == tag:
            _, langue, morceaux = self._ouverts.pop()
            if tag == "strong":
                self.gras.append(espaces("".join(morceaux)))
            else:
                self.blocs.append((tag, espaces("".join(morceaux)), langue))
        if tag == "main":
            self._dans_main = False

    def handle_data(self, data):
        if self._dans_main:
            self._morceaux.append(data)
            for _, _, morceaux in self._ouverts:
                morceaux.append(data)


def court(texte: str, longueur: int = 70) -> str:
    return texte if len(texte) <= longueur else texte[:longueur - 1] + "…"


def ecarts_version(texte: str, version: str, date: str) -> tuple[list[str], int]:
    """Version et date d'effet : texte exact, pas un préfixe (« Version 1.3 » n'est pas « Version 1.3.0 »).
    Rend aussi la position du texte qui suit la date, où commence la politique."""
    ecarts, debut = [], 0
    for attendu in (f"Version {version}", f"Entrée en vigueur le {date}"):
        trouve = re.search(re.escape(attendu) + r"(?!\.?\d)", texte)
        if trouve:
            debut = max(debut, trouve.end())
        else:
            ecarts.append(f"absent de la page : « {attendu} » (DocumentVersion de l'app)")
    return ecarts, debut


def ecarts_entete(page: Contenu, textes: list[tuple[str, str]], version: str, date: str) -> list[str]:
    """Avant l'introduction, la page n'a que les phrases « en français seulement » (blocs avec lang),
    le titre et la ligne de version, comme l'app (LegalDocumentView)."""
    introduction = sans_markdown(textes[0][1])
    fin = next((i for i, (_, texte, _) in enumerate(page.blocs) if texte == introduction), None)
    if fin is None:
        return []  # introduction absente : déjà signalée par ecarts_texte
    permis = {("h1", TITRE), ("p", f"Version {version} · Entrée en vigueur le {date}")}
    return [f"bloc de la page absent de l'app, avant l'introduction : <{balise}> « {court(texte)} »"
            for balise, texte, langue in page.blocs[:fin] if not langue and (balise, texte) not in permis]


def ecarts_texte(texte: str, debut: int, textes: list[tuple[str, str]]) -> tuple[list[str], set[str]]:
    """Texte mis à plat : chaque phrase de l'app, dans l'ordre, sans rien entre deux phrases.
    Rend aussi les phrases introuvables, pour ne pas les signaler deux fois."""
    ecarts, absentes, position = [], set(), debut
    for _, brut in textes:
        attendu = sans_markdown(brut)
        while position < len(texte) and texte[position] == " ":
            position += 1
        if texte.startswith(attendu, position):
            position += len(attendu)
            continue
        trouve = texte.find(attendu, position)
        if trouve == -1:
            absentes.add(attendu)
            ecarts.append(f"phrase de l'app absente de la page, ou hors de sa place : « {attendu} »")
        else:
            ecarts.append(f"texte de la page absent de l'app, avant « {court(attendu, 40)} » : "
                          f"« {court(texte[position:trouve].strip())} »")
            position = trouve + len(attendu)
    reste = texte[position:].strip()
    if reste:
        ecarts.append(f"texte de la page absent de l'app, après la dernière phrase : « {court(reste)} »")
    return ecarts, absentes


def ecarts_blocs(page: Contenu, textes: list[tuple[str, str]], absentes: set[str]) -> list[str]:
    """Sorte de bloc : chaque phrase de l'app est seule dans un bloc de la page, de la même sorte."""
    ecarts, suivant = [], 0
    for balise, brut in textes:
        attendu = sans_markdown(brut)
        if attendu in absentes:
            continue
        indice = next((i for i in range(suivant, len(page.blocs)) if page.blocs[i][1] == attendu), None)
        if indice is None:
            ecarts.append(f"phrase de l'app qui n'est pas seule dans son bloc sur la page (<{balise}> "
                          f"dans l'app) : « {court(attendu)} »")
            continue
        if page.blocs[indice][0] != balise:
            ecarts.append(f"sorte de bloc différente : <{page.blocs[indice][0]}> sur la page, <{balise}> "
                          f"dans l'app : « {court(attendu)} »")
        suivant = indice + 1
    return ecarts


def ecarts_gras(page: Contenu, textes: list[tuple[str, str]]) -> list[str]:
    """Gras : les mêmes passages, dans le même ordre, ni plus ni moins."""
    gras_app = [sans_markdown(g) for _, brut in textes for g in re.findall(r"\*\*([^*]+)\*\*", brut)]
    ecarts = []
    for operation, a1, a2, b1, b2 in difflib.SequenceMatcher(a=gras_app, b=page.gras,
                                                              autojunk=False).get_opcodes():
        if operation in ("delete", "replace"):
            ecarts.extend(f"gras de l'app absent de la page : « {g} »" for g in gras_app[a1:a2])
        if operation in ("insert", "replace"):
            ecarts.extend(f"gras de la page absent de l'app : « {g} »" for g in page.gras[b1:b2])
    return ecarts


def comparer(politique: str, consentement: str, html: str) -> list[str]:
    """Écarts entre la page et la politique de l'app ; liste vide si elles sont identiques."""
    textes = textes_de_la_politique(politique)
    version, date = version_et_date(consentement)
    page = Contenu(html)
    ecarts, debut = ecarts_version(page.texte, version, date)
    ecarts += ecarts_entete(page, textes, version, date)
    ecarts_du_texte, absentes = ecarts_texte(page.texte, debut, textes)
    return ecarts + ecarts_du_texte + ecarts_blocs(page, textes, absentes) + ecarts_gras(page, textes)


def main() -> int:
    arguments = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arguments.add_argument("politique", type=Path, help="LegalDocument+PrivacyPolicy.swift de l'app")
    arguments.add_argument("consentement", type=Path, help="UserConsent.swift de l'app")
    arguments.add_argument("--page", type=Path, default=RACINE / "confidentialite" / "index.html")
    options = arguments.parse_args()
    try:
        politique = options.politique.read_text(encoding="utf-8")
        consentement = options.consentement.read_text(encoding="utf-8")
        ecarts = comparer(politique, consentement, options.page.read_text(encoding="utf-8"))
        version, date = version_et_date(consentement)
        nombre = len(textes_de_la_politique(politique))
    except (OSError, UnicodeDecodeError, FormatInattendu) as erreur:
        print(f"✗ lecture impossible : {erreur}", file=sys.stderr)
        return 2
    for ecart in ecarts:
        print(f"✗ {ecart}", file=sys.stderr)
    if ecarts:
        print(f"✗ {options.page} diffère de la politique de l'app ({len(ecarts)} écart(s))", file=sys.stderr)
        return 1
    print(f"✓ {options.page} identique à la politique de l'app : version {version}, en vigueur le {date}, "
          f"{nombre} textes dans le même ordre et les mêmes blocs, gras compris")
    return 0


if __name__ == "__main__":
    sys.exit(main())
