"""Genere les pages de coachingproapp.com depuis src/*.md (titres, paragraphes,
listes, liens, gras), plus l'accueil et la page 404. Sans dependance : python3 build.py.

Les marqueurs {editeur}, {hebergeur} et {contact} des sources sont remplaces par
les valeurs de la table [legal] de .socle/projet.toml (une seule source).
Les textes legaux n'existent qu'en francais, comme dans l'app : leurs pages portent,
en anglais et en espagnol, la phrase de LegalFrenchOnlyBanner (catalogue de l'app)."""
import html
import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).parent
LANGS = ("fr", "en", "es")
LANG_NAMES = {"fr": "Français", "en": "English", "es": "Español"}

# Sorte de page -> langue -> (chemin, libelle). Les chemins sont des URL saisies dans
# App Store Connect : ils ne changent pas, et finissent par / (sinon Pages redirige). Une sorte sans "en" ni "es" n'existe qu'en
# francais (texte legal).
PAGES = {
    "support": {
        "fr": ("/assistance/", "Assistance"),
        "en": ("/en/support/", "Support"),
        "es": ("/es/soporte/", "Soporte"),
    },
    "legal-notice": {
        "fr": ("/mentions-legales/", "Mentions légales"),
    },
}
# Libelle d'un lien vers une page en francais seulement, depuis une page en anglais ou en espagnol.
FRENCH_ONLY_LABELS = {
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
    "fr": {"lang": "Langue", "site": "Pages du site"},
    "en": {"lang": "Language", "site": "Site pages"},
    "es": {"lang": "Idioma", "site": "Páginas del sitio"},
}
TAGLINE = "Coaching Pro est une application iOS pour les coachs sportifs et leurs clients."
NOT_FOUND = "Page introuvable."
LEGAL = tomllib.loads((ROOT / ".socle" / "projet.toml").read_text(encoding="utf-8"))["legal"]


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
    return f'<a href="{path}"{attr}>{html.escape(label)}</a>'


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
    links = " · ".join(anchor(kind, lang) for kind in PAGES)
    return f'<footer><nav aria-label="{LABELS[lang]["site"]}">{links}</nav></footer>'


def switch(lang: str, kind: str) -> str:
    links = " ".join(
        f'<a href="{PAGES[kind][other][0]}" hreflang="{other}"'
        f'{" aria-current=\"page\"" if other == lang else ""}>{other.upper()}</a>'
        for other in PAGES[kind])
    return f'<nav aria-label="{LABELS[lang]["lang"]}">{links}</nav>'


def french_only_notice() -> str:
    return "\n".join(f'<p class="langue" lang="{lang}">{html.escape(text)}</p>'
                     for lang, text in FRENCH_ONLY_NOTICE.items())


def document(lang: str, title: str, body: str, nav: str = "") -> str:
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header><a class="brand" href="/">Coaching Pro</a>{nav}</header>
<main>
{body}
</main>
{footer(lang)}
</body>
</html>
"""


def home_body(intro: str) -> str:
    parts = ["<h1>Coaching Pro</h1>", f"<p>{html.escape(intro)}</p>"]
    for lang in LANGS:
        attr = "" if lang == "fr" else f' lang="{lang}"'
        items = "".join(f"<li>{anchor(kind, lang)}</li>" for kind in PAGES)
        parts.append(f"<h2{attr}>{LANG_NAMES[lang]}</h2>")
        parts.append(f"<ul{attr}>{items}</ul>")
    return "\n".join(parts)


def write(relative: str, content: str) -> None:
    out = ROOT / relative
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(relative)


write("index.html", document("fr", "Coaching Pro", home_body(TAGLINE)))
write("404.html", document("fr", "Page introuvable · Coaching Pro",
                           home_body(f"{NOT_FOUND} {TAGLINE}")))
for kind, langs in PAGES.items():
    for lang, (path, label) in langs.items():
        source = (ROOT / "src" / f"{kind}-{lang}.md").read_text(encoding="utf-8")
        body = to_html(substitute(source))
        if len(langs) == 1:
            body = french_only_notice() + "\n" + body
            nav = ""
        else:
            nav = switch(lang, kind)
        write(path.strip("/") + "/index.html",
              document(lang, f"{label} · Coaching Pro", body, nav))
