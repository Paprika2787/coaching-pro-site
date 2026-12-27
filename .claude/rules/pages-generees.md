---
paths:
  - "build.py"
  - "src/**"
  - "index.html"
  - "style.css"
  - "assets/**"
  - "404.html"
  - "assistance/**"
  - "confidentialite/**"
  - "mentions-legales/**"
  - "en/**"
  - "es/**"
  - "scripts/verifier-pages.sh"
  - "tests/**"
  - "_config.yml"
---

# Pages générées

- Toutes les pages HTML (accueils et 404 comprises) sortent de `python3 build.py` : on modifie `src/home.toml`,
  `src/*.md` ou `build.py`, jamais la page HTML à la main (la prochaine régénération l'écraserait, et `verifier-pages.sh` la
  signale).
- Le chemin d'une page est une URL saisie dans App Store Connect : il ne change pas. Une page ajoutée entre dans
  `PAGES` de `build.py`, dans `PAGES_ATTENDUES` de `scripts/verifier-pages.sh` et dans `CHEMINS` de
  `tests/test_pages.py`.
- Une sorte de page avec la seule langue `fr` dans `PAGES` est un texte légal en français seulement : `build.py`
  y ajoute la phrase de `LegalFrenchOnlyBanner` en anglais et en espagnol (catalogue de l'app), et les pages en
  anglais et en espagnol y renvoient avec `hreflang="fr"` et un libellé qui le dit (`FRENCH_ONLY_LABELS`).
- Éditeur, hébergeur du site, contact : jamais écrits en dur dans les sources (sauf la politique, plus bas), toujours `{editeur}`,
  `{hebergeur}`, `{contact}` (valeurs de `[legal]` du profil). `{hebergeur}` ne désigne que l'hébergeur du site
  (GitHub) : celui des données de l'app (Supabase) s'écrit à la main dans `src/legal-notice-fr.md`.
- Politique de confidentialité (`src/privacy-policy-fr.md`) : recopie mot pour mot de `LegalDocument.privacyPolicy`
  de l'app (rubriques numérotées, intertitres `###`, définitions « terme » puis « : détail », notes après `---`),
  sous la ligne « Version … · Entrée en vigueur le … » de `DocumentVersion` ; seul `{contact}` y est un marqueur,
  l'éditeur s'y écrit comme dans l'app. Nouvelle version dans l'app : recopier, régénérer, mettre à jour
  `POLITIQUE_VERSION` et `RUBRIQUES_POLITIQUE` de `tests/test_pages.py`, puis `scripts/comparer-politique.py`
  sur les fichiers d'`origin/main` de l'app doit répondre ✓ (commande dans `CLAUDE.md`).
- Libellés de l'app (onglet, lignes de menu, groupe) : recopiés de `Localizable.xcstrings` de l'app (dépôt
  privé), en gras, et vérifiés par `tests/test_pages.py` ; un libellé changé dans l'app se change ici aussi.
- Aucune ressource d'un autre domaine (police, script, image, mesure d'audience) : tout est servi par le site
  (`assets/`, `style.css`, `favicon.png`), y compris la police Manrope (`@font-face` local) ; `tests/test_pages.py`
  vérifie que chaque ressource est un chemin local qui existe.
- Accueil (`src/home.toml`) : il ne décrit que ce que l'app fait, vérifié sur ses écrans, sans chiffre ni promesse
  (point 13 de la conformité). Un libellé de l'app qui contient un chiffre (période « 7 jours », « 30 jours »,
  « 12 mois ») n'est pas une promesse : il est admis tel quel.
- Accueil, textes et textes alternatifs : ni paiement dans l'app, ni abonnement, ni facturation électronique (CGU :
  app gratuite, aucun paiement n'y transite) ; `tests/test_accueil.py` le vérifie en fr, en et es.
- Accueil, passages entre les blocs (`rooms` et `passage` de `build.py`) : un coach va de salle en salle, puis à son
  bureau (`OFFICE`, la section des devis et factures). Décor en SVG masqué aux lecteurs d'écran, animé par la seule
  feuille de style au défilement : ni script, ni texte caché avant l'animation, rien ne bouge avec « réduire les
  animations » ; un navigateur sans `animation-timeline` montre le dessin fixe, porte ouverte.
- Publication : `_config.yml` exclut de GitHub Pages tout ce qui n'est pas le site ; un fichier ajouté hors
  des pages (source, outil, note) y entre.
