# Roadmap

This is the plan for Cursor Studio. Released work is listed in the [changelog](CHANGELOG.md). Planned items can change order or scope before they ship.

## Released

| Version | Theme | Features |
| --- | --- | --- |
| 1.0 | Native overlay | Omarchy Shell overlay, menu entry, real cursor previews, size selection, search, verified downloads, offline packs, Restore, English and Arabic |
| 1.1 | Browsing | Grid and list views, families, previews before download, favorites, recent selections, remembered sizes, left-handed filter. Shipped as part of 1.2.0 |
| 1.2 | Trials and matching | Ten-second desktop trials with automatic rollback, cursor and size assignments per Omarchy theme, light and dark defaults |
| 1.3 | Expanded gallery | 122 choices from 22 cursor projects, every published accent, 24 left-handed variants, zip releases |

## Now: stabilize 1.3

Fixes ship as 1.3.x from `main`.

- Watch for download sources that move or change. A changed archive fails its checksum and is rejected.
- Test an upgrade from 1.0.3 and 1.2.0 with an applied cursor. The cursor, its size and Restore must survive.
- Decide whether downloaded packs of retired themes (Breeze, Material, Quintom, Sunity) stay listed as Offline. Today only installed copies stay listed.

## Next: 1.4 theme management

Developed on `feature/1.4`.

1. Import a cursor theme from a local archive, with the same validation as curated downloads. This comes first.
2. Import from a URL.
3. Remove themes that the plugin installed.
4. Export and import preferences, including favorites, sizes and theme assignments.
5. Hyprcursor support. Today only themes with Xcursor files are listed.
6. Optional top-bar shortcut that opens the overlay.

## Later: 1.5 customization

- Profiles that switch a set of preferences together.
- Side-by-side comparison of two cursors.
- Animated previews.
- Accent colors, where a theme's license permits modification.

## Not planned

- Bundling installable cursor files in the repository. Themes are downloaded from pinned upstream releases and keep their own licenses.
- Running installers, package builds or other downloaded code.
- Changes that need administrator privileges.
