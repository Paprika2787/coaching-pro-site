---
paths:
  - "assets/**"
  - "favicon.png"
  - "src/home.toml"
  - "src/legal-notice-fr.md"
  - "build.py"
  - "tests/test_pages.py"
  - "tests/test_video.py"
---

# Images et vidéo du site

- Seules sont publiées les photos d'Unsplash déjà utilisées par l'app (`design/photo-credits.md` du dépôt privé),
  les captures de l'app (instantanés de ses tests ou captures de sa vidéo de présentation, `assets/ecrans/`, en
  WebP), son icône, et la vidéo de présentation avec ses deux affiches (`assets/video/`). `test_images_publiees`
  échoue sur toute autre image ou vidéo.
- Jamais de fichier du kit SportScape (Pixlayer, UI8) : sa licence interdit de redistribuer les fichiers, et le dépôt
  est public. Ses photos n'apparaissent qu'à l'intérieur des captures et de la vidéo de l'app.
- Une photo ajoutée entre dans `PHOTOS` de `tests/test_pages.py` (photographe, page Unsplash), dans `PHOTO_SIZES`
  de `build.py`, dans la rubrique « Crédits » de `src/legal-notice-fr.md`, et son empreinte SHA-256 (calculée une
  fois les métadonnées retirées) dans `EMPREINTES` de `tests/test_pages.py`. Une image remplacée (capture refaite,
  photo recadrée) change d'empreinte : la mettre à jour dans le même commit.
- Aucune métadonnée dans une image publiée (Exif, XMP, 8BIM, bloc PNG `eXIf`) : JPEG réencodé par
  `ffmpeg -map_metadata -1`, blocs de métadonnées retirés des PNG.
- Une image porte ses dimensions dans le HTML (`width`, `height`) et un texte alternatif dans la langue de la page ;
  une capture de l'app (en français) le dit en anglais et en espagnol (« in French », « en francés »). Une capture
  qui montre des montants, des mesures, des notes ou des statistiques les dit « données d'exemple » (« with sample data », « con datos de
  ejemplo »), pour ne pas se lire comme un résultat promis.
- Photos réduites à 960 px de côté (JPEG qualité 78), captures en WebP (`cwebp -q 88`) : téléphone en 390 × 844,
  ou en 780 × 1688 (capture nette, 2x) affichée en 390 × 844 ; iPad, carte joueur et Apple Watch au double de leur
  taille affichée, avec leur cadre dans `SCREENS` de `build.py` et `TAILLES` de `tests/test_accueil.py`.

## Vidéo de présentation

- Quatre fichiers, rendus par le projet vidéo de l'app (Remotion) : `assets/video/presentation-16-9.mp4` et
  `assets/video/presentation-9-16.mp4` (10 Mo au plus chacun), et leurs affiches (l'image 90 de chaque rendu) :
  `assets/video/presentation-16-9.webp` (1920 × 1080) et `assets/video/presentation-9-16.webp` (1080 × 1920).
- Remplacer la vidéo, pour chaque format (`16-9`, puis `9-16`) :
  1. sans métadonnées, sans réencoder : `ffmpeg -i RENDU.mp4 -map 0:v:0 -c copy -map_metadata -1 -map_chapters -1
     -fflags +bitexact -movflags +faststart assets/video/presentation-FORMAT.mp4` ;
  2. affiche : `ffmpeg -i RENDU.mp4 -vf "select=eq(n\,90)" -frames:v 1 affiche.png`, puis
     `cwebp -q 88 affiche.png -o assets/video/presentation-FORMAT.webp` ;
  3. empreintes des quatre fichiers dans `EMPREINTES` de `tests/test_pages.py` ;
  4. si les scènes changent : `[xx.video]` de `src/home.toml` et `SCENES` de `tests/test_video.py`, en trois langues ;
  5. chaque photo d'Unsplash visible dans la vidéo : rubrique « Crédits » de `src/legal-notice-fr.md`.
