---
paths:
  - "assets/**"
  - "favicon.png"
  - "src/home.toml"
  - "src/legal-notice-fr.md"
  - "build.py"
  - "tests/test_pages.py"
---

# Images du site

- Seules sont publiées les photos d'Unsplash déjà utilisées par l'app (`design/photo-credits.md` du dépôt privé),
  les captures de l'app (instantanés de ses tests, `assets/ecrans/`, en WebP) et son icône. `test_images_publiees`
  échoue sur toute autre image.
- Jamais de fichier du kit SportScape (Pixlayer, UI8) : sa licence interdit de redistribuer les fichiers, et le dépôt
  est public. Ses photos n'apparaissent qu'à l'intérieur des captures de l'app.
- Une photo ajoutée entre dans `PHOTOS` de `tests/test_pages.py` (photographe, page Unsplash), dans `PHOTO_SIZES`
  de `build.py`, dans la rubrique « Crédits » de `src/legal-notice-fr.md`, et son empreinte SHA-256 (calculée une
  fois les métadonnées retirées) dans `EMPREINTES` de `tests/test_pages.py`. Une image remplacée (capture refaite,
  photo recadrée) change d'empreinte : la mettre à jour dans le même commit.
- Aucune métadonnée dans une image publiée (Exif, XMP, 8BIM, bloc PNG `eXIf`) : JPEG réencodé par
  `ffmpeg -map_metadata -1`, blocs de métadonnées retirés des PNG.
- Une image porte ses dimensions dans le HTML (`width`, `height`) et un texte alternatif dans la langue de la page ;
  une capture de l'app (en français) le dit en anglais et en espagnol (« in French », « en francés »). Une capture
  qui montre des montants ou des statistiques les dit « données d'exemple » (« with sample data », « con datos de
  ejemplo »), pour ne pas se lire comme un résultat promis.
- Photos réduites à 960 px de côté (JPEG qualité 78), captures en WebP (`cwebp -q 88`) recadrées en 390 × 844.
