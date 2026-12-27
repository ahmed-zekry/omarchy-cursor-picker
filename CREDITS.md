# Cursor sources

Cursor Studio is an independent project for Omarchy. The MIT license in this repository covers the plugin code. The repository includes no installable cursor sets. Each downloaded theme retains its upstream terms. Review the linked sources before sharing a collection.

| Themes | Source | Download |
| --- | --- | --- |
| Bibata Modern and Original in Ice, Classic, Amber (including left-handed variants) | [ful1e5](https://github.com/ful1e5/Bibata_Cursor) | GitHub release v2.0.7 |
| Phinger Dark, Light (including left-handed variants) | [phisch](https://github.com/phisch/phinger-cursors) | GitHub release v2.2 |
| Catppuccin Mocha in 16 accents | [Catppuccin](https://github.com/catppuccin/cursors) | GitHub release v2.0.0 |
| Capitaine Dark, Light | [Keeferrourke](https://github.com/keeferrourke/capitaine-cursors) | Arch archive |
| Apple Cursor, White | [ful1e5](https://github.com/ful1e5/apple_cursor) | GitHub release v2.0.1 |
| Rosé Pine, Dawn | [Rosé Pine](https://github.com/rose-pine/cursor) | GitHub release v1.1.0 |
| Nordzy, White (including left-handed variants) | [gboehm](https://gitlab.com/gboehm/Nordzy-cursors) | GitLab release v2.5.0 |
| BreezeX Dark, Light, Black | [ful1e5](https://github.com/ful1e5/BreezeX_Cursor) | GitHub release v2.0.1 |
| GoogleDot Black, White, Blue, Red | [ful1e5](https://github.com/ful1e5/Google_Cursor) | GitHub release v2.0.0 |
| Vimix Dark, White | [Vince Liuice](https://github.com/vinceliuice/Vimix-cursors) | Arch archive |
| WhiteSur | [Vince Liuice](https://github.com/vinceliuice/WhiteSur-cursors) | GitHub archive e190baf |
| Graphite Dark, Light, Dark Nord, Light Nord | [Vince Liuice](https://github.com/vinceliuice/Graphite-cursors) | GitHub archive 0249b10 |
| Qogir, Manjaro, Ubuntu, each with a White variant | [Vince Liuice](https://github.com/vinceliuice/Qogir-icon-theme) | GitHub archive 2025-02-15 |
| Volantes, Light | [Varlesh](https://github.com/varlesh/volantes-cursors) | [Pling](https://www.pling.com/p/1356095/) |
| Layan, White, Border | [Vince Liuice](https://github.com/vinceliuice/Layan-cursors) | GitHub archive b8c4689 |
| Fluent, Dark | [Vince Liuice](https://github.com/vinceliuice/Fluent-icon-theme) | GitHub archive 2026-07-27 |
| Oreo in 19 colors | [Varlesh](https://github.com/varlesh/oreo-cursors) | [Pling](https://www.pling.com/p/1360254/) |
| Future | [yeyushengfan258](https://github.com/yeyushengfan258/Future-cursors) | GitHub archive 587c14d |
| Comix and Comix Slim in Blue, White, Green, Black, Orange, Red | [limitland](https://gitlab.com/limitland/comixcursors) | Arch archive |
| Left-handed Comix and Comix Slim in the same colors | [limitland](https://gitlab.com/limitland/comixcursors) | [Project site](https://limitland.gitlab.io/comixcursors/) release 0.10.1 |
| Banana, Blue, Green, Red | [ful1e5](https://github.com/ful1e5/banana-cursor) | GitHub release v2.0.0 |
| Hackneyed, Dark (including left-handed variants) | [Richard Ferreira](https://gitlab.com/Enthymeme/hackneyed-x11-cursors) | [OpenDesktop](https://www.opendesktop.org/p/999998/) |
| Adwaita | [GNOME](https://gitlab.gnome.org/GNOME/adwaita-icon-theme) | Arch archive |

For OpenDesktop and Pling the plugin resolves temporary HTTPS links through the OpenDesktop public API. The source IDs, file slots, archive URLs and expected SHA-256 checksums are in [sources.json](sources.json).

## Bundled preview images

The `previews/` directory contains 488 static PNG renderings of the first frame nearest 64 pixels from the 122 curated Xcursor variants. They show the arrow, hand, text and horizontal resize shapes. They retain their respective original artwork licenses. These are display assets, with no installable Xcursor or Hyprcursor files included. The plugin code remains MIT-licensed.

The verified archive sources and SHA-256 hashes in [sources.json](sources.json) identify the releases used. The [preview generator](tools/generate_previews.py) reproduces the PNG files from prepared offline packs of those releases.

| Preview family | Artwork attribution and corresponding upstream source | Terms |
| --- | --- | --- |
| Bibata Modern and Original, including left-handed | [ful1e5, Bibata Cursor v2.0.7](https://github.com/ful1e5/Bibata_Cursor/tree/v2.0.7) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Phinger, including left-handed | [Philipp Schaffrath (phisch), Phinger Cursors v2.2](https://github.com/phisch/phinger-cursors/tree/v2.2) | [CC BY-SA 4.0](docs/artwork-licenses/CC-BY-SA-4.0.txt) |
| Catppuccin Mocha | [Catppuccin, Cursors v2.0.0](https://github.com/catppuccin/cursors/tree/v2.0.0), a modification of Volantes | [GPL-2.0](docs/artwork-licenses/GPL-2.0.txt), [authors](docs/artwork-licenses/catppuccin-AUTHORS.txt) |
| Capitaine | [Keefer Rourke and contributors, Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors), based on Breeze | [LGPL-3.0 or later](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Capitaine-COPYING.txt) |
| Apple Cursor | [ful1e5, Apple Cursor v2.0.1](https://github.com/ful1e5/apple_cursor/tree/v2.0.1) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Rosé Pine | [Rosé Pine, Cursor v1.1.0](https://github.com/rose-pine/cursor/tree/v1.1.0), based on BreezeX | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Nordzy, including left-handed | [gboehm, Nordzy Cursors v2.5.0](https://gitlab.com/gboehm/Nordzy-cursors/-/tree/v2.5.0), based on Vimix and cz-Viator | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| BreezeX | [ful1e5, BreezeX Cursor v2.0.1](https://github.com/ful1e5/BreezeX_Cursor/tree/v2.0.1), based on KDE Breeze | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| GoogleDot | [ful1e5, Google Cursor v2.0.0](https://github.com/ful1e5/Google_Cursor/tree/v2.0.0) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Vimix | [Vince Liuice, Vimix Cursors](https://github.com/vinceliuice/Vimix-cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| WhiteSur | [Vince Liuice, WhiteSur Cursors](https://github.com/vinceliuice/WhiteSur-cursors/tree/e190baf618ed95ee217d2fd45589bd309b37672b) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Graphite | [Vince Liuice, Graphite Cursors](https://github.com/vinceliuice/Graphite-cursors/tree/0249b10b36d30746f08fcb925d456fedb3c54b9d) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Qogir | [Vince Liuice, Qogir cursor source](https://github.com/vinceliuice/Qogir-icon-theme/tree/2025-02-15/src/cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Volantes | [Alexey Varfolomeev, Volantes Cursors](https://github.com/varlesh/volantes-cursors/tree/b13a4bbf6bd1d7e85fadf7f2ecc44acc198f8d01) | [GPL-2.0](docs/artwork-licenses/GPL-2.0.txt), [authors](docs/artwork-licenses/volantes-AUTHORS.txt) |
| Layan | [Vince Liuice, Layan Cursors](https://github.com/vinceliuice/Layan-cursors/tree/b8c46895b64ac52ee538629d274a2787b3c0921e) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Fluent | [Vince Liuice, Fluent cursor source](https://github.com/vinceliuice/Fluent-icon-theme/tree/2026-07-27/cursors) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Oreo | [Alexey Varfolomeev, Oreo Cursors](https://github.com/varlesh/oreo-cursors) | [GPL-2.0](docs/artwork-licenses/GPL-2.0.txt), [authors](docs/artwork-licenses/oreo-AUTHORS.txt) |
| Future | [yeyushengfan258, Future Cursors](https://github.com/yeyushengfan258/Future-cursors/tree/587c14d2f5bd2dc34095a4efbb1a729eb72a1d36) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Comix, including left-handed | [Jens Luetkens and contributors, ComixCursors 0.10.1](https://gitlab.com/limitland/comixcursors/-/tree/0.10.1) | [GPL-3.0 or later](docs/artwork-licenses/GPL-3.0.txt), [copyright notice](docs/artwork-licenses/comix-COPYING.txt), [authors](docs/artwork-licenses/comix-AUTHORS.txt) |
| Banana | [ful1e5, Banana Cursor v2.0.0](https://github.com/ful1e5/banana-cursor/tree/v2.0.0) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Hackneyed, including Dark and left-handed | [Richard Ferreira, Hackneyed 0.9.3](https://gitlab.com/Enthymeme/hackneyed-x11-cursors/-/tree/0.9.3) | MIT/X11, notice below |
| Adwaita | [GNOME Project, Adwaita Icon Theme 51.0](https://gitlab.gnome.org/GNOME/adwaita-icon-theme/-/tree/51.0) | [LGPL-3.0 option](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Adwaita-COPYING.txt) |

## Screenshot artwork

The main [theme selection screenshot](preview.png) shows the Cursor Studio 1.3 grid with the first nine families and the top edge of the next row. Cursor thumbnails are rendered from the original Xcursor files and scaled for presentation. Each depicted cursor retains its original license, listed below. The plugin code remains MIT-licensed.

| Artwork visible | Attribution and source | License |
| --- | --- | --- |
| Bibata Modern, Bibata Original | [ful1e5, Bibata Cursor v2.0.7](https://github.com/ful1e5/Bibata_Cursor/tree/v2.0.7) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Phinger | [Philipp Schaffrath (phisch), Phinger Cursors v2.2](https://github.com/phisch/phinger-cursors/tree/v2.2) | [CC BY-SA 4.0](docs/artwork-licenses/CC-BY-SA-4.0.txt) |
| Catppuccin Mocha | [Catppuccin, Cursors v2.0.0](https://github.com/catppuccin/cursors/tree/v2.0.0), a modification of Volantes | [GPL-2.0](docs/artwork-licenses/GPL-2.0.txt), [authors](docs/artwork-licenses/catppuccin-AUTHORS.txt) |
| Capitaine | [Keefer Rourke and contributors, Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors), based on KDE Breeze | [LGPL-3.0 or later](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Capitaine-COPYING.txt) |
| Apple Cursor | [ful1e5, Apple Cursor v2.0.1](https://github.com/ful1e5/apple_cursor/tree/v2.0.1) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Rosé Pine | [Rosé Pine, Cursor v1.1.0](https://github.com/rose-pine/cursor/tree/v1.1.0), based on BreezeX | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Nordzy | [gboehm, Nordzy Cursors v2.5.0](https://gitlab.com/gboehm/Nordzy-cursors/-/tree/v2.5.0) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| BreezeX | [ful1e5, BreezeX Cursor v2.0.1](https://github.com/ful1e5/BreezeX_Cursor/tree/v2.0.1) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| GoogleDot, partly visible | [ful1e5, Google Cursor v2.0.0](https://github.com/ful1e5/Google_Cursor/tree/v2.0.0) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Vimix, partly visible | [Vince Liuice, Vimix Cursors](https://github.com/vinceliuice/Vimix-cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| WhiteSur, partly visible | [Vince Liuice, WhiteSur Cursors](https://github.com/vinceliuice/WhiteSur-cursors/tree/e190baf618ed95ee217d2fd45589bd309b37672b) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |

The [size selection screenshot](docs/size-preview.png) shows Hackneyed 0.9.3 in the Omarchy interface. The following license accompanies the Hackneyed cursor artwork.

Copyright (C) Richard Ferreira

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the
"Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish,
distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice and this permission notice shall be
included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR THE COPYRIGHT HOLDERS
BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH
THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Except as contained in this notice, the name(s) of the above copyright
holders shall not be used in advertising or otherwise to promote the sale,
use or other dealings in this Software without prior written authorization.
