"""Genere les pages de coachingproapp.com, sans dependance : python3 build.py.

- Accueil en francais, anglais et espagnol (/, /en/, /es/) depuis src/home.toml.
- Pages de texte depuis src/*.md (titres, intertitres ###, paragraphes, listes, definitions
  « terme » puis « : detail », filet ---, liens, gras) : assistance (fr, en, es), politique de
  confidentialite (fr, recopiee de l'app) et mentions legales (fr), plus la page 404.

Les marqueurs {editeur}, {hebergeur} et {contact} des sources sont remplaces par
les valeurs de la table [legal] de .socle/projet.toml (une seule source).
Les textes legaux n'existent qu'en francais, comme dans l'app : leurs pages portent,
en anglais et en espagnol, la phrase de LegalFrenchOnlyBanner (catalogue de l'app).
Toutes les ressources (police, photos, captures, video, icone, feuille de style) sont servies
par le site : aucune ne vient d'un autre domaine."""
import html
import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).parent
# Sorte de page -> langue -> (chemin, libelle). Les chemins sont des URL saisies dans
# App Store Connect : ils ne changent pas, et finissent par / (sinon Pages redirige).
# Une sorte sans "en" ni "es" n'existe qu'en francais (texte legal).
HOME = {"fr": "/", "en": "/en/", "es": "/es/"}
PAGES = {
    "support": {
        "fr": ("/assistance/", "Assistance"),
        "en": ("/en/support/", "Support"),
        "es": ("/es/soporte/", "Soporte"),
    },
    "privacy-policy": {
        "fr": ("/confidentialite/", "Politique de confidentialité"),
    },
    "legal-notice": {
        "fr": ("/mentions-legales/", "Mentions légales"),
    },
}
# Libelle d'un lien vers une page en francais seulement, depuis une page en anglais ou en espagnol.
FRENCH_ONLY_LABELS = {
    "privacy-policy": {"en": "Privacy policy (in French)", "es": "Política de privacidad (en francés)"},
    "legal-notice": {"en": "Legal notice (in French)", "es": "Aviso legal (en francés)"},
}
# LegalFrenchOnlyBanner de l'app, en anglais et en espagnol (Localizable.xcstrings).
FRENCH_ONLY_NOTICE = {
    "en": "This legal document is available in French only. An official translation will be "
          "published after legal review.",
    "es": "Este documento legal está disponible solo en francés. Se publicará una traducción "
          "oficial tras la revisión jurídica.",
}
LABELS = {
    "fr": {"lang": "Langue", "site": "Pages du site", "home": "Accueil de Coaching Pro"},
    "en": {"lang": "Language", "site": "Site pages", "home": "Coaching Pro home"},
    "es": {"lang": "Idioma", "site": "Páginas del sitio", "home": "Inicio de Coaching Pro"},
}
# Page 404 : un message par langue, chacun avec le lien vers l'accueil de sa langue.
NOT_FOUND = {
    "fr": ("Page introuvable", "Cette adresse ne mène à aucune page du site de Coaching Pro.",
           "Revenir à l'accueil"),
    "en": ("Page not found", "This address does not lead to any page of the Coaching Pro site.",
           "Go to the home page"),
    "es": ("Página no encontrada", "Esta dirección no lleva a ninguna página del sitio de Coaching Pro.",
           "Ir a la página de inicio"),
}
LEGAL = tomllib.loads((ROOT / ".socle" / "projet.toml").read_text(encoding="utf-8"))["legal"]
TEXTS = tomllib.loads((ROOT / "src" / "home.toml").read_text(encoding="utf-8"))
# Dimensions des images, ecrites dans le HTML pour que la page ne saute pas au chargement.
# Captures : (largeur, hauteur) affichees et cadre. Les captures nettes (2x) ont le double de pixels.
SCREEN = (390, 844, "telephone")
SCREENS = {
    "clients": (683, 512, "tablette"),
    "carte-joueur": (390, 259, "vignette"),
    "montre-agenda": (208, 248, "montre"),
    "montre-seance": (208, 248, "montre"),
}
# Video de presentation (carte 537) : memes fichiers francais sur les trois accueils. style.css
# affiche le format 16:9 a partir de 768 px de large, et le format 9:16 en dessous.
VIDEOS = {"16-9": (1920, 1080), "9-16": (1080, 1920)}
PHOTO_SIZES = {"saut-ecart": (960, 640), "montees-genoux": (640, 960), "squat-kettlebell": (960, 640)}
ARROW = ('<svg class="fleche" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" '
         'focusable="false"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')

# Passage entre deux blocs, dessine comme sur un plan : le mur, la porte et le trajet du coach (le point).
# Le dernier passage mene au bureau (devis et factures, puis statistiques). Decor pur, masque aux lecteurs
# d'ecran ; style.css l'anime au defilement.
DOOR = ('<path class="passage-arc" d="M84 48A48 48 0 0 1 36 96"/><path class="passage-jambage" d="M36 42v12M84 42v12"/>'
        '<path class="passage-porte" d="M36 48v48"/>')
DESK = ('<rect class="passage-bureau" x="20" y="126" width="80" height="24" rx="5"/>'
        '<path class="passage-bureau" d="M46 138h28M46 118a14 14 0 0 1 28 0"/>')
OFFICE = "facturation"


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def link(kind: str, lang: str) -> tuple[str, str, str]:
    """(chemin, libelle, langue de la page visee) du lien vers une sorte de page depuis une langue."""
    if lang in PAGES[kind]:
        path, label = PAGES[kind][lang]
        return path, label, lang
    path, _ = PAGES[kind]["fr"]
    return path, FRENCH_ONLY_LABELS[kind][lang], "fr"


def anchor(kind: str, lang: str) -> str:
    path, label, target = link(kind, lang)
    attr = "" if target == lang else f' hreflang="{target}"'
    return f'<a href="{path}"{attr}>{esc(label)}</a>'


def inline(text: str) -> str:
    out = html.escape(text, quote=False)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    # Le texte est deja echappe (&, <, >) : seuls les guillemets restent a echapper dans l'URL.
    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                 lambda m: f'<a href="{m.group(2).replace(chr(34), "&quot;")}">{m.group(1)}</a>',
                 out)
    contact = html.escape(LEGAL["contact"])
    return out.replace(contact, f'<a href="mailto:{contact}">{contact}</a>')


def to_html(markdown: str) -> str:
    parts, items = [], []

    def flush():
        if items:
            parts.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for block in markdown.strip().split("\n\n"):
        lines = block.strip().splitlines()
        if lines[0].startswith("# "):
            flush(); parts.append(f"<h1>{inline(lines[0][2:].strip())}</h1>")
        elif lines[0].startswith("## "):
            flush(); parts.append(f"<h2>{inline(lines[0][3:].strip())}</h2>")
        elif lines[0].startswith("### "):
            flush(); parts.append(f"<h3>{inline(lines[0][4:].strip())}</h3>")
        elif lines == ["---"]:
            flush(); parts.append("<hr>")
        elif (len(lines) % 2 == 0 and all(l.startswith(": ") for l in lines[1::2])
              and not any(l.startswith(": ") for l in lines[0::2])):
            # Definitions (duree de conservation, droit) : une ligne « terme », puis « : detail ».
            flush(); parts.append("<dl>" + "".join(
                f"<dt>{inline(term)}</dt><dd>{inline(detail[2:])}</dd>"
                for term, detail in zip(lines[0::2], lines[1::2])) + "</dl>")
        elif all(l.startswith("- ") for l in lines):
            items.extend(inline(l[2:]) for l in lines); flush()
        else:
            flush(); parts.append(f"<p>{inline(' '.join(lines))}</p>")
    flush()
    return "\n".join(parts)


def substitute(markdown: str) -> str:
    for key in ("editeur", "hebergeur", "contact"):
        markdown = markdown.replace("{" + key + "}", LEGAL[key])
    return markdown


def footer(lang: str) -> str:
    links = "".join(f"<li>{anchor(kind, lang)}</li>" for kind in PAGES)
    return (f'<footer class="pied"><nav aria-label="{LABELS[lang]["site"]}"><ul>{links}</ul></nav>'
            f'<p class="pied-marque">Coaching Pro</p></footer>')


def switch(lang: str, paths: dict[str, str]) -> str:
    links = " ".join(
        f'<a href="{paths[other]}" hreflang="{other}"'
        f'{" aria-current=\"page\"" if other == lang else ""}>{other.upper()}</a>'
        for other in paths)
    return f'<nav class="langues" aria-label="{LABELS[lang]["lang"]}">{links}</nav>'


def french_only_notice() -> str:
    return "\n".join(f'<p class="langue" lang="{lang}">{esc(text)}</p>'
                     for lang, text in FRENCH_ONLY_NOTICE.items())


def document(lang: str, title: str, body: str, nav: str = "", kind: str = "texte",
             description: str = "") -> str:
    meta = f'\n<meta name="description" content="{esc(description)}">' if description else ""
    home = HOME.get(lang, "/")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>{meta}
<link rel="icon" href="/favicon.png" type="image/png">
<link rel="stylesheet" href="/style.css">
</head>
<body class="page-{kind}">
<header class="entete"><a class="marque" href="{home}" aria-label="{LABELS[lang]["home"]}"><img src="/assets/icone.png" alt="" width="40" height="40"><span>Coaching Pro</span></a>{nav}</header>
<main>
{body}
</main>
{footer(lang)}
</body>
</html>
"""


def photo_card(card: dict, index: int) -> str:
    width, height = PHOTO_SIZES[card["photo"]]
    return (f'<figure class="carte carte-{index}">'
            f'<img src="/assets/photos/{card["photo"]}.jpg" alt="{esc(card["alt"])}" '
            f'width="{width}" height="{height}">'
            f'<figcaption><strong>{esc(card["titre"])}</strong>'
            f'<span>{esc(card["detail"])}</span></figcaption></figure>')


def capture(screen: str, alt: str, extra: str = "") -> str:
    width, height, frame = SCREENS.get(screen, SCREEN)
    return (f'<figure class="{frame}{extra}"><img src="/assets/ecrans/{screen}.webp" '
            f'alt="{esc(alt)}" width="{width}" height="{height}"></figure>')


def feature(f: dict) -> str:
    visual, extra = capture(f["ecran"], f["alt"]), ""
    if "ecran_bis" in f:
        visual = f'<div class="montres">{visual}{capture(f["ecran_bis"], f["alt_bis"])}</div>'
    if SCREENS.get(f["ecran"], SCREEN)[2] == "tablette":
        extra = " fonction-large"
    return (f'<section class="fonction{extra}"><div class="fonction-texte"><h2>{esc(f["titre"])}</h2>'
            f'<p>{esc(f["texte"])}</p></div>{visual}</section>')


def passage(office: bool) -> str:
    height, end, desk, extra = (174, 112, DESK, " passage-au-bureau") if office else (96, 96, "", "")
    return (f'<div class="passage{extra}" aria-hidden="true"><svg viewBox="0 0 120 {height}" width="120" '
            f'height="{height}" focusable="false">{DOOR}{desk}<path class="passage-trajet" d="M60 0V{end}"/>'
            f'<circle class="passage-coach" cx="60" cy="{112 if office else 48}" r="5"/></svg></div>')


def rooms(features: list[dict]) -> str:
    """Sections de fonctions, reliees par un passage jusqu'au bureau ; ensuite, on y reste."""
    screens = [f["ecran"] for f in features]
    office = screens.index(OFFICE)
    return "".join((passage(i == office) if 0 < i <= office else "") + feature(f) for i, f in enumerate(features))


def video_section(v: dict) -> str:
    videos = "".join(
        f'<video class="video-{ratio}" controls playsinline preload="none" '
        f'poster="/assets/video/presentation-{ratio}.webp" src="/assets/video/presentation-{ratio}.mp4" '
        f'width="{width}" height="{height}" aria-label="{esc(v["nom"])}"></video>'
        for ratio, (width, height) in VIDEOS.items())
    scenes = "".join(f"<li><strong>{esc(title)}</strong> <span>{esc(text)}</span></li>" for title, text in v["scenes"])
    return (f'<section class="video"><h2>{esc(v["titre"])}</h2><p>{esc(v["texte"])}</p>{videos}'
            f'<details><summary>{esc(v["resume"])}</summary><ol>{scenes}</ol></details></section>')


def home_body(lang: str) -> str:
    t = TEXTS[lang]
    support = PAGES["support"][lang][0]
    cards = "".join(photo_card(card, i) for i, card in enumerate(t["cartes"], start=1))
    facts = "".join(f"<li>{esc(fact)}</li>" for fact in t["faits"])
    features = rooms(t["fonctions"])
    more = "".join(f"<li>{esc(item)}</li>" for item in t["aussi"]["liste"])
    return f"""<section class="hero">
<div class="hero-texte">
<h1>{esc(t["accroche"])}</h1>
<p class="chapo">{esc(t["chapo"])}</p>
<div class="hero-actions"><p class="pastille">{esc(t["pastille"])}</p><a class="lien-fleche" href="{support}">{esc(t["lien_assistance"])}{ARROW}</a></div>
</div>
<div class="hero-visuel">
<div class="cartes">{cards}</div>
{capture("programme-seances", t["ecran_hero"], " telephone-hero")}
</div>
</section>
<ul class="faits">{facts}</ul>
{video_section(t["video"])}
<p class="note-captures">{esc(t["note_captures"])}</p>
<div class="fonctions">{features}</div>
<section class="aussi"><h2>{esc(t["aussi"]["titre"])}</h2><ul>{more}</ul></section>
<section class="final">
<h2>{esc(t["final_titre"])}</h2>
<p>{esc(t["final_texte"])}</p>
<a class="bouton" href="{support}">{esc(t["final_bouton"])}</a>
</section>"""


def not_found_body() -> str:
    titre, texte, lien = NOT_FOUND["fr"]
    parts = [f"<h1>{esc(titre)}</h1>", f"<p>{esc(texte)}</p>",
             f'<p><a class="bouton" href="/">{esc(lien)}</a></p>']
    for lang in ("en", "es"):
        titre, texte, lien = NOT_FOUND[lang]
        parts.append(f'<p class="autre-langue" lang="{lang}"><strong>{esc(titre)}.</strong> {esc(texte)} '
                     f'<a href="{HOME[lang]}">{esc(lien)}</a></p>')
    return "\n".join(parts)


def write(relative: str, content: str) -> None:
    out = ROOT / relative
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(relative)


def page_file(path: str) -> str:
    """Fichier d'une URL de dossier : / -> index.html, /en/support/ -> en/support/index.html."""
    return (path.strip("/") + "/index.html").lstrip("/")


for lang, path in HOME.items():
    write(page_file(path), document(lang, TEXTS[lang]["titre"], home_body(lang),
                                    switch(lang, HOME), "accueil", TEXTS[lang]["chapo"]))
write("404.html", document("fr", f"{NOT_FOUND['fr'][0]} · Coaching Pro", not_found_body()))
for kind, langs in PAGES.items():
    for lang, (path, label) in langs.items():
        source = (ROOT / "src" / f"{kind}-{lang}.md").read_text(encoding="utf-8")
        body = to_html(substitute(source))
        if len(langs) == 1:
            body = french_only_notice() + "\n" + body
            nav = ""
        else:
            nav = switch(lang, {other: p for other, (p, _) in langs.items()})
        write(page_file(path), document(lang, f"{label} · Coaching Pro", body, nav))
