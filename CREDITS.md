# Cursor sources

Cursor Studio is an independent project for Omarchy. The MIT license in this repository covers the plugin code. The repository includes no installable cursor sets. Each downloaded theme retains its upstream terms. Review the linked sources before sharing a collection.

| Themes | Source | Download |
| --- | --- | --- |
| Bibata Modern Ice, Classic, Amber (including left-handed variants) | [ful1e5](https://github.com/ful1e5/Bibata_Cursor) | GitHub release v2.0.7 |
| Vimix Dark, White | [Vince Liuice](https://github.com/vinceliuice/Vimix-cursors) | Arch archive |
| Nordzy (including left-handed variant) | [gboehm](https://gitlab.com/gboehm/Nordzy-cursors) | GitLab release v2.5.0 |
| Adwaita | [GNOME](https://gitlab.gnome.org/GNOME/adwaita-icon-theme) | Arch archive |
| Capitaine Dark, Light | [Keeferrourke](https://github.com/keeferrourke/capitaine-cursors) | Arch archive |
| Hackneyed | [Richard Ferreira](https://gitlab.com/Enthymeme/hackneyed-x11-cursors) | [OpenDesktop](https://www.opendesktop.org/p/999998/) |
| Comix Blue, White, Green | [limitland](https://gitlab.com/limitland/comixcursors) | Arch archive |
| Quintom Ink, Snow | [Burning Cube](https://gitlab.com/Burning_Cube/quintom-cursor-theme) | GitLab archive d23e573 |
| Breeze Dark | [KDE](https://invent.kde.org/plasma/breeze) | Arch archive |
| Qogir | [Vince Liuice](https://github.com/vinceliuice/Qogir-icon-theme) | GitHub archive 2025-02-15 |
| Material, Dark, Light | [Varlesh](https://github.com/varlesh/material-cursors) | [Pling](https://www.pling.com/p/1346778/) |
| Sunity | [alvatip](https://github.com/alvatip/Sunity-cursors) | GitHub release 2.0 |

For OpenDesktop and Pling the plugin resolves temporary HTTPS links through the OpenDesktop public API. The source IDs, file slots, archive URLs and expected SHA-256 checksums are in [sources.json](sources.json).

## Bundled preview images

The `previews/` directory contains 100 static PNG renderings of the first frame nearest 64 pixels from the 25 curated Xcursor variants. They show the arrow, hand, text and horizontal resize shapes. They retain their respective original artwork licenses. These are display assets, with no installable Xcursor or Hyprcursor files included. The plugin code remains MIT-licensed.

The verified archive sources and SHA-256 hashes in [sources.json](sources.json) identify the releases used. The [preview generator](tools/generate_previews.py) reproduces the PNG files from prepared offline packs of those releases.

| Preview family | Artwork attribution and corresponding upstream source | Terms |
| --- | --- | --- |
| Bibata Modern, including left-handed | [ful1e5, Bibata Cursor v2.0.7](https://github.com/ful1e5/Bibata_Cursor/tree/v2.0.7) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Vimix | [Vince Liuice, Vimix Cursors](https://github.com/vinceliuice/Vimix-cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Nordzy, including left-handed | [gboehm, Nordzy Cursors v2.5.0](https://gitlab.com/gboehm/Nordzy-cursors/-/tree/v2.5.0), based on Vimix and cz-Viator | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Adwaita | [GNOME Project, Adwaita Icon Theme 51.0](https://gitlab.gnome.org/GNOME/adwaita-icon-theme/-/tree/51.0) | [LGPL-3.0 option](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Adwaita-COPYING.txt) |
| Capitaine | [Keefer Rourke and contributors, Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors), based on Breeze | [LGPL-3.0 or later](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Capitaine-COPYING.txt) |
| Hackneyed | [Richard Ferreira, Hackneyed 0.9.3](https://gitlab.com/Enthymeme/hackneyed-x11-cursors/-/tree/0.9.3) | MIT/X11, notice below |
| Comix | [Jens Luetkens and contributors, ComixCursors](https://gitlab.com/limitland/comixcursors) | [GPL-3.0 or later](docs/artwork-licenses/GPL-3.0.txt), [copyright notice](docs/artwork-licenses/comix-COPYING.txt), [authors](docs/artwork-licenses/comix-AUTHORS.txt) |
| Quintom | [Burning Cube, Quintom Cursors](https://gitlab.com/Burning_Cube/quintom-cursor-theme/-/tree/d23e573) | [GPL-3.0 option](docs/artwork-licenses/GPL-3.0.txt), [upstream notice](docs/artwork-licenses/quintom-COPYING.txt) |
| Breeze Dark | [Ken Vermette and KDE contributors, Breeze 6.8.3 cursor source](https://invent.kde.org/plasma/breeze/-/tree/v6.8.3/cursors/Breeze) | [Upstream COPYING](docs/artwork-licenses/breeze-COPYING.txt), [COPYING-ICONS](docs/artwork-licenses/breeze-COPYING-ICONS.txt), [authors](docs/artwork-licenses/breeze-AUTHORS.txt). Arch package specifies [LGPL-2.0 or later](docs/artwork-licenses/LGPL-2.0-or-later.txt). |
| Qogir | [Vince Liuice, Qogir cursor source](https://github.com/vinceliuice/Qogir-icon-theme/tree/2025-02-15/src/cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Material | [Alexey Varfolomeev, Material Cursors](https://github.com/varlesh/material-cursors/tree/2a5f302) | [GPL-2.0](docs/artwork-licenses/GPL-2.0.txt), [authors](docs/artwork-licenses/material-AUTHORS.txt) |
| Sunity | [alvatip, Sunity 2.0](https://github.com/alvatip/Sunity-cursors/tree/2.0), based on Breeze and Radioactive | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |

## Screenshot artwork

The main [theme selection screenshot](preview.png) shows the Cursor Studio 1.2 grid with Adwaita installed and five other downloadable families or themes. Cursor thumbnails are rendered from the original Xcursor files and scaled for presentation. The depicted artwork retains its original license. The main screenshot is available under GPL-3.0, and the plugin code remains MIT-licensed.

| Artwork visible | Attribution and source | License |
| --- | --- | --- |
| Bibata Modern Ice | [ful1e5, Bibata Cursor v2.0.7](https://github.com/ful1e5/Bibata_Cursor/tree/v2.0.7) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Vimix Dark | [Vince Liuice, Vimix Cursors](https://github.com/vinceliuice/Vimix-cursors), based on Capitaine | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Nordzy | [gboehm, Nordzy Cursors v2.5.0](https://gitlab.com/gboehm/Nordzy-cursors/-/tree/v2.5.0) | [GPL-3.0](docs/artwork-licenses/GPL-3.0.txt) |
| Adwaita | [GNOME Project, Adwaita Icon Theme 51.0](https://gitlab.gnome.org/GNOME/adwaita-icon-theme/-/tree/51.0) | [LGPL-3.0](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Adwaita-COPYING.txt) |
| Capitaine Dark | [Keefer Rourke and contributors, Capitaine Cursors](https://github.com/keeferrourke/capitaine-cursors), based on KDE Breeze | [LGPL-3.0 or later](docs/artwork-licenses/LGPL-3.0.txt), [upstream notice](docs/artwork-licenses/Capitaine-COPYING.txt) |
| Hackneyed | [Richard Ferreira, Hackneyed 0.9.3](https://gitlab.com/Enthymeme/hackneyed-x11-cursors/-/tree/0.9.3) | MIT/X11, notice below |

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
