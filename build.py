"""Genere les pages de coachingproapp.com, sans dependance : python3 build.py.

- Accueil en francais, anglais et espagnol (/, /en/, /es/) depuis src/home.toml.
- Pages de texte depuis src/*.md (titres, intertitres ###, paragraphes, listes, definitions
  « terme » puis « : detail », filet ---, liens, gras) : assistance (fr, en, es), politique de
  confidentialite (fr, recopiee de l'app) et mentions legales (fr), plus la page 404.

Les marqueurs {editeur}, {hebergeur} et {contact} des sources sont remplaces par
les valeurs de la table [legal] de .socle/projet.toml (une seule source).
Les textes legaux n'existent qu'en francais, comme dans l'app : leurs pages portent,
en anglais et en espagnol, la phrase de LegalFrenchOnlyBanner (catalogue de l'app).
Toutes les ressources (police, photos, captures, icone, feuille de style) sont servies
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
SCREEN_SIZE = (390, 844)
PHOTO_SIZES = {"saut-ecart": (960, 640), "montees-genoux": (640, 960), "squat-kettlebell": (960, 640)}
ARROW = ('<svg class="fleche" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" '
         'focusable="false"><path d="M3 8h10M9 4l4 4-4 4" fill="none" stroke="currentColor" '
         'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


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


def phone(screen: str, alt: str, extra: str = "") -> str:
    width, height = SCREEN_SIZE
    return (f'<figure class="telephone{extra}"><img src="/assets/ecrans/{screen}.webp" '
            f'alt="{esc(alt)}" width="{width}" height="{height}"></figure>')


def home_body(lang: str) -> str:
    t = TEXTS[lang]
    support = PAGES["support"][lang][0]
    cards = "".join(photo_card(card, i) for i, card in enumerate(t["cartes"], start=1))
    facts = "".join(f"<li>{esc(fact)}</li>" for fact in t["faits"])
    features = "".join(
        f'<section class="fonction"><div class="fonction-texte"><h2>{esc(f["titre"])}</h2>'
        f'<p>{esc(f["texte"])}</p></div>{phone(f["ecran"], f["alt"])}</section>'
        for f in t["fonctions"])
    return f"""<section class="hero">
<div class="hero-texte">
<h1>{esc(t["accroche"])}</h1>
<p class="chapo">{esc(t["chapo"])}</p>
<div class="hero-actions"><p class="pastille">{esc(t["pastille"])}</p><a class="lien-fleche" href="{support}">{esc(t["lien_assistance"])}{ARROW}</a></div>
</div>
<div class="hero-visuel">
<div class="cartes">{cards}</div>
{phone("programme-seances", t["ecran_hero"], " telephone-hero")}
</div>
</section>
<ul class="faits">{facts}</ul>
<div class="fonctions">{features}</div>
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
