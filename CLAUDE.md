# coaching-pro-site

Site public de Coaching Pro (coachingproapp.com), publié par GitHub Pages depuis `main` (racine) : accueil de
présentation de l'app et assistance en fr, en et es, politique de confidentialité et mentions légales en français,
plus la 404. Ses URL sont saisies dans App Store Connect.
Dépôt **public** : ni secret, ni code ni donnée de l'app (dépôt privé `Paprika2787/coaching-pro`), ni adresse
personnelle dans un commit (adresse « noreply » de GitHub réglée dans la config locale du clone : ne pas la changer).

Profil : `.socle/projet.toml`
Process : skill `carte` du socle (cartes du projet Coaching Pro)

## Commandes

- `python3 build.py` : régénère toutes les pages HTML depuis `src/home.toml` (accueil) et `src/*.md` (sans
  dépendance).
- `bash scripts/verifier-pages.sh` (étape tests de `socle ci`) : pages régénérées identiques à l'index git, pages
  attendues présentes, liens internes valides, puis `tests/` (HTML généré ; cas d'échec du script, rejoués sur
  une copie). Une page régénérée se relit puis s'indexe (`git add`) avant `socle ci --all`.
- `python3 -I scripts/comparer-politique.py` suivi de `LegalDocument+PrivacyPolicy.swift` et `UserConsent.swift`
  de l'app, tels qu'ils sont sur `origin/main` de coaching-pro (extraits par `git show` dans un dossier
  temporaire, jamais copiés ici) : la page `/confidentialite/` a-t-elle la version, la date et le texte de l'app ?
  Hors CI (le dépôt de l'app est privé) : à lancer à chaque changement de la politique.

## Règles du projet

- Pages générées : `.claude/rules/pages-generees.md`.
- Textes et libellés repris de l'app (chemins de menu, délai de réponse, phrase « en français seulement ») :
  recopiés de `Localizable.xcstrings` et de la politique de l'app, vérifiés par `tests/test_pages.py`.
- Politique de confidentialité : recopie mot pour mot de celle de l'app (`.claude/rules/pages-generees.md`).
- Images et vidéo : `.claude/rules/images.md` (photos créditées, captures de l'app, vidéo de présentation, aucun
  fichier du kit SportScape).
- Éditeur, hébergeur du site et contact : table `[legal]` du profil, citée par `{editeur}`, `{hebergeur}` et
  `{contact}` ; mêmes éditeur et contact que `[legal]` de coaching-pro.

## Où chercher

- `build.py` : accueils (`HOME`), sortes de page et chemins par langue (`PAGES`), pages en français seulement,
  gabarit, pied de page.
- `src/` : textes source ; `tests/` ; `style.css` (couleurs et police Manrope du design system de l'app) ;
  `assets/` (police, photos, captures, vidéo, icône) ; `CNAME` (domaine de Pages) ; `_config.yml` (Pages ne publie que
  le site : sources, outils et notes exclus).
