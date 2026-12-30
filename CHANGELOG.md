# Changelog

## 1.4.1

- Check the size of a zip archive's file list before reading it. Opening the Import page previously read the whole list of every zip in the Downloads folder, however long, before the entry limit applied. A list above 4 MiB is now refused from the last 64 KiB of the file alone, and so are zip64 and multi-part archives. The same check runs before an archive is imported, before a curated zip is unpacked and before a Hyprcursor shape is previewed.
- Apply the scan time limit to zip archives on the Import page. It previously applied to tar archives only.

## 1.4.0

- Add Tint to the curated collection and list it first. Its three families, Tint, Tint Arc and Tint Tail, come in 24 colorways, one for each theme that ships with Omarchy, with left-handed variants: 144 choices, downloaded one theme at a time from the Tint 1.1.0 release. The collection now has 266 choices.
- Match every Omarchy theme with its Tint colorway in one step. **Match all with Tint…** on the Theme assignments page, or **Match all themes…** inside a Tint family, shows what will be downloaded and replaced, then assigns each theme its cursor, turns on automatic switching and applies the current one. Themes without a Tint colorway keep their assignment.
- Install the vector Hyprcursor shapes of a curated theme beside its Xcursor files when the theme provides them.
- List up to 256 local themes after the collection. The limit previously counted the curated themes too.
- Group imported Tint cursor themes into their three families: Tint, Tint Arc and Tint Tail.
- Import cursor themes from a local tar or zip archive. The new Import page (Ctrl+I) lists the archives in the Downloads folder that contain a cursor theme and accepts the path of any other archive. Imports use the same restricted unpacking as curated downloads and never replace an installed or curated theme.
- Remove an imported theme from its size page with the trash button or the Delete key. Curated themes, themes installed by hand and any cursor in use cannot be removed. Removing a theme also clears its favorite, saved size and theme assignments.
- Label imported themes as Imported in the list.
- Import from an `https://` link typed into the Import page. The archive is downloaded over HTTPS only and installed like a local one.
- Export settings to a file in the Downloads folder and import them on another computer. Automatic switching is never taken from a file.
- Support Hyprcursor themes. Imports keep Hyprcursor shapes alongside Xcursor files, and themes with Hyprcursor shapes only are listed, previewed and applied.
- Refuse redirects to protocols other than HTTPS for every download.
- Keep an imported theme's fallback. The `Inherits` line of the theme's own `index.theme` is carried over, so a cursor the theme lacks is taken from the theme it names. Themes imported before this change keep working and stay removable.
- Refresh X11 applications when the cursor changes. Apply, Restore, trials and theme matching now replace XWayland's default cursor, which previously kept the arrow of the theme that was active at login, and update the cursor variables Hyprland hands to the applications it starts. The login script does the same. Both steps are skipped when `xsetroot` is missing or Hyprland does not use the Lua configuration.

## 1.3.2

- Show the selected cursor in X11 applications such as Steam, which previously fell back to the system default. Apply, kept trials and theme matching now point the per-user `default` cursor theme at the selection, and Restore removes it. Restart an application that was already running.
- Leave a `default` cursor theme that belongs to the user untouched.
- Add Cursor Studio to the application launcher the first time the plugin is enabled, so a new installation can be opened without a terminal. The entry is added once and stays removed after `menu-remove`.

## 1.3.1

- Link the exact editable source revision for every bundled preview family, including Capitaine, Vimix and Oreo.
- Retain the upstream credits of Apple Cursor and Bibata to Adwaita, DMZ, Yaru and the Wedge loading animation.

## 1.3.0

- Replace the curated collection with 122 choices from 22 cursor projects: Bibata, Phinger, Catppuccin Mocha, Capitaine, Apple Cursor, Rosé Pine, Nordzy, BreezeX, GoogleDot, Vimix, WhiteSur, Graphite, Qogir, Volantes, Layan, Fluent, Oreo, Future, Comix, Banana, Hackneyed and Adwaita.
- Include every published color accent and all 24 official left-handed variants of Bibata, Phinger, Nordzy, Comix and Hackneyed. Bundle offline previews for each choice.
- Read zip releases and complete left-handed sets that inherit shapes from their base theme.
- Retire Breeze, Material, Quintom and Sunity from the collection. Installed copies, favorites and theme assignments that use them keep working.

## 1.2.0

- Release grid and list browsing, 25 offline previews, favorites, per-cursor sizes, desktop trials and theme assignments.
- Protect concurrent edits by leaving the shared Omarchy menu and Hyprland autostart files under the user’s editor. New installations use a dedicated launcher and login hook. Existing Appearance entries, saved assignments and Restore snapshots are supported.

## 1.2.0-beta.3

- Start from an Omarchy theme or assign a cursor directly from its size preview.
- Save with explicit switching controls and see when the assignment takes effect. Saving the active theme’s assignment while switching is enabled applies it immediately.

## 1.2.0-beta.2

- React to committed Omarchy theme changes from a native shell service instead of waiting for the asynchronous theme-set hook.
- Retain all existing mappings, retire the managed beta hook, and retry temporary desktop failures.

## 1.2.0-beta.1

- Try installed or offline-ready cursors on the desktop for ten seconds with an independent user-service rollback.
- Confirm or revert a temporary cursor from a compact, non-blocking confirmation panel.
- Save cursor and size associations for Omarchy themes, with optional light and dark mode fallbacks.
- Enable or disable automatic matching through a managed theme-set hook. No network activity occurs during a theme switch.

## 1.1.0-beta.2

- Bundle lightweight static previews for all 25 curated themes, including four cursor shapes each.
- Show the theme and size preview before downloading a missing theme.
- Retain the selected size when the verified download completes.
- Document the preview artwork sources and licenses.

## 1.1.0-beta.1

- Browse a responsive grid or list, switch between collection filters and group related cursor variants.
- Save favorites, recent selections, the preferred layout and sizes per theme.
- Filter left-handed variants and download four additional official Bibata Modern and Nordzy variants.
- Show transfer and archive preparation progress with cancellation.
- Isolate persistent cursor settings in a dedicated Hyprland Lua file and migrate the original startup block on Apply.

## 1.0.3

- Backport static first-run previews to the 21-theme stable release.
- Compare shapes and sizes before downloading, and retain the size afterward.
- Update the marketplace preview to show the clean-install experience.

## 1.0.2

- Rename Cursor Picker to Cursor Studio throughout the interface and documentation.
- Update the existing menu entry in place when the menu setup command is run again.
- Retain the plugin ID, repository URL, offline library and saved settings.

## 1.0.1

- Retire five accent variants from the collection and remove the related downloader and file conversion code.
- Keep previous installations on disk without listing them in the picker. The curated collection now contains 21 choices.

## 1.0.0

- Open Cursor Picker from the Omarchy menu and search installed or curated themes.
- Compare real pointer shapes on light and dark backgrounds before selecting a size.
- Download selected themes or prepare the curated collection for offline use.
- Restore the previous cursor and keep unrelated Hyprland configuration intact.
- Use the overlay in English or Arabic with keyboard or mouse navigation.
