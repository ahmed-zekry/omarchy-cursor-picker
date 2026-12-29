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
- Decide whether downloaded packs of retired themes (Breeze, Material, Quintom, Sunity) stay listed as Offline. Today only installed copies stay listed.

## Next: 1.4 theme management

Developed on `feature/1.4`.

1. Import a cursor theme from a local archive, with the same validation as curated downloads. Done on `feature/1.4`.
2. Import from a URL. Done on `feature/1.4`.
3. Remove themes that the user imported. Curated themes are not removable. Done on `feature/1.4`.
4. Export and import preferences, including favorites, sizes and theme assignments. Done on `feature/1.4`.
5. Hyprcursor support for imported and installed themes. Done on `feature/1.4`. Curated downloads still install Xcursor files only.
6. Top-bar shortcut that opens the overlay. Left out of 1.4: Omarchy places a plugin’s bar widget automatically on enable, so it could not be optional. A prototype is on `feature/1.4-bar-shortcut`.

### Open issues to fix before 1.4 is released

Found on 2026-12-29 while testing a cursor theme in real applications. Neither is fixed yet.

1. **Importing drops a theme's fallback.** `import_index()` in `library.py` rewrites the theme's `index.theme` without its
   `Inherits=` line. A cursor name the theme lacks then has no theme to fall back to. Keep the original `Inherits=` value
   when it names a theme, and keep recognising such a folder as imported.
2. **Newly started applications are handed a stale theme name.** After a theme is applied, applications that Hyprland
   starts still receive the `XCURSOR_THEME` and `HYPRCURSOR_THEME` of an earlier theme, while `XCURSOR_SIZE` is current.
   Seen in Folio, Steam and the shell process. It is harmless only while the stale name is not an installed theme, because
   the application then falls back to `~/.local/share/icons/default`, which the plugin points at the current theme. The
   cause is not confirmed: Hyprland appears to refresh the size but not the theme name on `hyprctl setcursor`. Confirm it,
   then set both variables in Hyprland when a theme is applied.

## Later: 1.5 customization

- Profiles that switch a set of preferences together.
- Side-by-side comparison of two cursors.
- Animated previews.
- Accent colors, where a theme's license permits modification.

## Not planned

- Bundling installable cursor files in the repository. Themes are downloaded from pinned upstream releases and keep their own licenses.
- Running installers, package builds or other downloaded code.
- Changes that need administrator privileges.
