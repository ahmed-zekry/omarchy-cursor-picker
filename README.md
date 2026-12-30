# Cursor Studio for Omarchy

Search cursor themes, try different sizes against dark and light backgrounds, then press **Enter** to apply. Cursor Studio runs as an on-demand overlay inside Omarchy Shell. It supports English and Arabic. Version 1.2 includes temporary desktop trials and optional per-theme cursor assignments.

![Cursor Studio theme selection grid with cursor families and offline thumbnails](preview.png)

## Install

Tested on Omarchy 4.6.3 with Hyprland 0.57.2 and Python 3.14. Requires the Omarchy shell, Python 3.14 with zstd support, hyprctl, GSettings with the GNOME desktop interface schema, and curl for optional downloads. No Python packages, package manager or administrator privileges are needed. Temporary trials also require the standard systemd user manager in the Omarchy session.

Review the code first. Omarchy plugins run with your user permissions.

```bash
omarchy plugin add https://github.com/ahmed-zekry/omarchy-cursor-picker.git --enable
```

Open the overlay directly at any time with this command.

```bash
omarchy-shell shell summon io.github.ahmed-zekry.cursor-picker '{}'
```

### Open from Super + Space

Cursor Studio adds itself to the application launcher the first time the plugin is enabled. Open **Super + Space → Apps** and select **Cursor Studio**, or search from the application launcher. The entry is a dedicated desktop-entry link in your user applications directory, and an existing file at that path is left alone. Existing **Appearance → Cursor Studio** entries still work.

The entry is added only once. Remove it with the first command below and it stays removed. Add it again with the second.

```bash
python3 -IB ~/.config/omarchy/plugins/io.github.ahmed-zekry.cursor-picker/picker.py menu-remove
python3 -IB ~/.config/omarchy/plugins/io.github.ahmed-zekry.cursor-picker/picker.py menu-add
```

If you prefer **Appearance → Cursor Studio**, add this entry inside the outer object of `~/.config/omarchy/extensions/omarchy-menu.jsonc` using your editor. Omarchy watches the file. Earlier versions may have added this entry already.

```jsonc
"appearance.ahmed-zekry-cursor-picker": {
  "label": "Cursor Studio",
  "icon": "󰇀",
  "description": "Mouse pointer themes and sizes",
  "action": "omarchy-shell shell summon io.github.ahmed-zekry.cursor-picker '{}'"
},
```

## Use

Open **Cursor Studio** from your configured menu entry or use the direct command above.

1. Browse the grid or list using the layout button. Use **All**, **Installed**, **Favorites**, **Recent**, or **Discover** to narrow the collection. Type a theme name to search individual variants, or open a family and use the handedness controls. Use the arrow keys to move, and press **Enter** or click a theme. Previews for every curated theme work immediately, including themes that have never been downloaded.
2. Choose a size with the arrow keys or mouse. The previously applied size for that cursor is suggested automatically. The preview uses a static frame from the actual theme, scaled to illustrate the selected size. Available shapes vary. Desktop scaling and the sizes supplied by the theme can affect the final result. If a theme has not been downloaded, select a size in the preview, then choose **Download** and confirm. Your chosen size is retained when you return to the preview.
   ![Hackneyed at 48 pixels in the Cursor Studio size view](docs/size-preview.png)

3. Press **Enter** or click **Apply now**. Reopen applications that still show the previous cursor. X11 applications running through XWayland, such as Steam, read the cursor once at startup, so quit them fully and start them again. They keep the cursor size your session started with. If your own configuration sets `XCURSOR_THEME`, these applications use that theme instead.

| Shortcut | Action |
| --- | --- |
| Arrow keys / Page Up / Page Down | Browse items or move between sizes |
| Enter | Open a family, select a theme or confirm Apply |
| Esc | Go back, clear search or close |
| Ctrl+G | Toggle grid and list |
| Ctrl+B | Toggle favorite on the highlighted individual theme |
| Ctrl+1–5 | All, Installed, Favorites, Recent, Discover |
| Ctrl+H | Cycle handedness within a family |
| Ctrl+D | Download the offline collection |
| Ctrl+R | Restore the previous cursor settings |

Click a heart to save a favorite. Recent shows up to 20 successfully applied themes. Layout, favorites, recents and remembered sizes are saved locally. Restore returns to the cursor and size used before the first change.

The curated collection contains 266 choices from 23 cursor projects: Tint, Bibata, Phinger, Catppuccin Mocha, Capitaine, Apple Cursor, Rosé Pine, Nordzy, BreezeX, GoogleDot, Vimix, WhiteSur, Graphite, Qogir, Volantes, Layan, Fluent, Oreo, Future, Comix, Banana, Hackneyed and Adwaita. Every color accent that a project publishes is included, grouped into families such as Bibata Modern and Bibata Original. Tint comes first. It is made by the author of Cursor Studio and has three families, Tint, Tint Arc and Tint Tail, each with one colorway for every theme that ships with Omarchy. Its vector Hyprcursor shapes are installed beside the Xcursor files. Catppuccin is limited to the Mocha flavor in its 16 accents. The 96 official left-handed variants of Tint, Bibata, Phinger, Nordzy, Comix and Hackneyed sit beside their right-handed counterparts. Additional installed left-handed variants are shown where recognized. Breeze, Material, Quintom and Sunity left the collection in 1.3. Installed copies of them remain listed and usable. Other detected local Xcursor themes follow. Detection looks for a readable `cursors/left_ptr` in the user's icon directories and system icon directories. Simple theme IDs with letters, digits, periods, underscores, plus and minus signs are supported. Up to 256 local themes are listed after the collection. Hyprcursor-only themes without Xcursor files are outside this release.

## Import your own theme

Select **Import** on the main screen, or press **Ctrl+I**, to install a cursor theme from a tar or zip archive, such as a release from a theme’s project page. The archive can be a file on your computer or an `https://` link.

- The page lists the archives in your Downloads folder that contain a cursor theme, newest first. Choose one with the arrow keys and **Enter**, or type the path of an archive stored elsewhere. Type or paste an `https://` link to download the archive first. Links are fetched over HTTPS only, up to 64 MB, and **Cancel** stops the download.
- Every cursor theme in the archive is installed into `~/.local/share/icons` and appears under **Installed**. A single theme opens directly on its size page.
- Only Xcursor files, their aliases and Hyprcursor shape files are copied. Scripts, installers and other files in the archive are ignored and nothing from it is run.
- A theme is skipped if one with the same name is already installed or belongs to the curated collection. Download curated themes from the collection instead, where their checksums are verified.
- Imported themes come from a source you chose. The plugin does not verify their origin or license.

### Hyprcursor themes

Cursor Studio lists, previews and applies themes in Hyprland’s Hyprcursor format, including themes that have no Xcursor files.

- An imported archive keeps both formats when it ships both. Hyprland then draws the sharper Hyprcursor shapes, and other applications use the Xcursor files.
- A theme with Hyprcursor shapes only is shown by Hyprland and by applications that use its cursor. Older applications that draw their own cursor, such as X11 applications, keep the default cursor. The size page says so before you apply.
- Previews of vector shapes are drawn with `rsvg-convert` from librsvg in a separate process. Without it, such a theme has no preview and still applies.
- Curated downloads still install Xcursor files only.

### Remove an imported theme

Imported themes are marked **Imported** in the list. Open one and select the trash button beside **Back**, or press **Delete**, then confirm. The theme’s files are deleted along with its favorite, saved size and theme assignments.

- Only themes imported through Cursor Studio can be removed. Curated themes from the collection and themes you installed yourself stay in place.
- Your current cursor, your login cursor and the cursor that **Restore** returns to cannot be removed. Apply or restore another cursor first.
- A theme whose folder you changed after importing it is treated as your own and is no longer removable from the plugin.

## Move your settings

The Import page also handles your settings: favorites, recent cursors, saved sizes and theme assignments.

- **Export settings** writes `cursor-studio-settings.json` to your Downloads folder.
- On another computer, copy that file into Downloads, open **Import** and choose it from the top of the list, or type its path. Confirm to replace the settings there.
- Automatic switching is never taken from the file. It keeps the setting of the computer you import on.
- Cursor themes are not part of the file. A favorite or assignment for a theme that is not installed appears once that theme is installed or imported.

## Try a cursor on the desktop

After choosing a theme and size, select **Try 10s**. If the cursor is downloadable, download it first. Cursor Studio temporarily changes the live pointer and opens a small confirmation panel in the corner of the display. Move the pointer over other windows to try it.

- **Keep** saves the selected theme and size as your persistent cursor.
- **Revert** restores the previous cursor.
- The independent transient systemd user service restores the previous cursor after ten seconds if you do nothing, even when the overlay closes or the shell reloads.

A saved offline cursor pack may be unpacked for the trial. No startup settings or recent-history entries change until Keep. If another tool sets a different cursor during the trial, that newer selection takes precedence. Individual applications may still retain their own cursor until reopened.

## Automatic cursor matching

1. Open **Theme assignments** and choose an Omarchy theme, such as **Nord**, even while another theme is active.
2. Pick a cursor from the previews and choose its size. If it needs a download, confirm the download and continue with the same size.
3. Choose **Save assignment**. When automatic switching is off, choose **Save and enable switching** to turn it on, or **Save only** to leave it off. Automatic switching starts off on a fresh install.

With switching enabled, saving an assignment for the current theme applies it immediately. An assignment for another theme takes effect when you switch to it. You can also start in the cursor browser, choose a size and use **Assign to a theme…**. Both paths update the same assignment.

### Match every theme at once

Tint is drawn in the colors of each theme that ships with Omarchy, so one step can give every theme its own cursor:

1. Open **Theme assignments** and choose **Match all with Tint…**, or open the Tint, Tint Arc or Tint Tail family in the browser and choose **Match all themes…**.
2. Pick the family, the hand and the size. The page states what will happen before anything changes: how many themes are matched, how many cursor themes are downloaded and their size, how many existing assignments are replaced, and which of your themes have no Tint colorway.
3. Choose **Match all themes**. The missing cursors are downloaded and verified, each theme is assigned its colorway, automatic switching is turned on and the cursor for the current theme is applied.

Themes without a Tint colorway, such as ones you made yourself, keep their assignment, and so do the light and dark defaults. A theme whose cursor could not be downloaded is left as it was. Run the match again to finish, or to change the family, hand or size. Every assignment can still be changed or removed on its own afterwards.

The assignments screen shows each theme’s cursor and size, with a **Remove** action beside saved assignments. The light and dark defaults at the bottom cover themes without their own assignment. A theme with neither a specific assignment nor a matching default keeps the current cursor.

The plugin's small shell service watches the committed Omarchy theme name and checks your saved mappings when it changes. This works independently of delayed application retints or theme hooks. Disabling automatic matching retains your saved associations and stops applying them. Upgrades retire the exact managed hook from earlier betas, keeping any custom hooks untouched. No background downloads are performed. If a theme is switched during a live trial, the trial is reverted before applying any association.

## Downloads and privacy

- **Installed** uses an existing theme. **Offline** uses a saved pack and unpacks it only when applied. **Download** asks before contacting a source. No network requests run at startup or while searching. The static curated preview images ship with the plugin (about 900 KB) and are available even when no themes have been installed or downloaded.
- **Download all** prepares 266 choices for offline use from 227 archives (about 176 MB), including copies of installed favorites from the collection. A download may include several variants. The progress bar shows the current archive and the overall archive count. Cancel closes the download operation and previously completed packs remain available. A failed source leaves completed downloads available.
- [Source credits](CREDITS.md) and [pinned checksums](sources.json) document the downloads. The helper reads cursor data from HTTPS tar and zip archives, including several Arch archives, without installing packages or running downloaded code. If the archive changes, the plugin rejects it. Report a stale download link with its theme name.
- Opening the Import page reads the file names in your Downloads folder and the member names inside its archives to find cursor themes, within a time limit and a size limit for each archive's file list. Nothing is uploaded, and an archive is unpacked only when you select it.
- Local installs go into `~/.local/share/icons`. Personal packs are in `~/.local/share/cursor-picker/packs`. Previews for installed or cached themes are generated in `~/.cache/cursor-picker/previews`. These paths follow XDG data and cache settings.
- The previous cursor and preferences are saved under `~/.local/share/io.github.ahmed-zekry.cursor-picker`. Apply updates GSettings and the live Hyprland cursor. It also writes `~/.local/share/icons/default/index.theme`, a one-line theme that inherits your selection, because X11 applications such as Steam load the theme called `default` and do not follow the live cursor. A `default` theme of your own is left untouched. Apply also replaces XWayland's default cursor with `xsetroot`, when it is installed, and updates the cursor variables in Hyprland for the applications it starts. An X11 application that is already open keeps the cursor size it read when it started. One started from the Omarchy launcher shows the chosen theme at the size that was set at login. Hyprland sets the size variables back to Omarchy's 24 px whenever its config is reloaded, which every Omarchy theme change does, so an X11 application started afterwards may show the chosen theme at that size until the next Apply or login. On a fresh installation it saves the login cursor in this same private directory and registers it with Omarchy through a dedicated link at `~/.config/omarchy/hooks/post-boot.d/io.github.ahmed-zekry.cursor-picker`. Restore removes the plugin’s login override and its `default` theme, and recovers the previous cursor and size.

### Upgrading from an earlier version

- **1.0.x inline startup settings.** If you previously applied a cursor and see a migration message, open `~/.config/hypr/autostart.lua` in your editor. Remove only the generated block from `-- BEGIN cursor-picker` through `-- END cursor-picker`, inclusive, then retry **Apply now** or **Restore**. Keep the existing `before.json` snapshot. Your earlier cursor and size remain available to Restore.
- **Development builds with a loader.** If the block loads `hypr/cursor-studio.lua`, you can keep it. Cursor Studio continues to update its dedicated Lua file. Restore leaves a harmless empty override if the original setup had none, so the existing loader can still run.
- The plugin never writes `hypr/autostart.lua` or `omarchy/extensions/omarchy-menu.jsonc` during setup, Apply, Restore, removal, or failure recovery.

## Remove

Finish or revert any active trial before removal. To revert your selection, choose **Restore** or run the restore command below. Omit that command to keep your current theme. Disable automatic matching before removal. The shell service stops when the plugin is disabled or removed. The menu helper removes its own application launcher link. If you remove the plugin without it, delete the leftover link `~/.local/share/applications/io.github.ahmed-zekry.cursor-picker.desktop` yourself. If you have an Appearance entry, remove its named row in your editor.

```bash
plugin="$HOME/.config/omarchy/plugins/io.github.ahmed-zekry.cursor-picker"
python3 -IB "$plugin/picker.py" auto-switch off
python3 -IB "$plugin/picker.py" restore
python3 -IB "$plugin/picker.py" menu-remove
omarchy plugin remove io.github.ahmed-zekry.cursor-picker
```

The uninstaller leaves cursor themes, offline packs and previews in your account. Other tools may use these files. You can remove unneeded packs and thumbnails manually. Keep any theme still selected in your desktop settings.

## Development

```bash
omarchy plugin validate .
qmllint -I "$OMARCHY_PATH/shell" *.qml
python3 -B -m unittest discover -s tests
node tests/test_browser.js  # optional development check, requires Node.js
```

For troubleshooting, run `python3 -IB picker.py list` from the plugin directory. If Apply fails, check for conflicting settings in the marked cursor block or a symlinked autostart file. The helper logs failures to standard error.

## License

[MIT](LICENSE) for the plugin. See [credits](CREDITS.md) for bundled static preview artwork and third-party themes, including the upstream licenses and corresponding sources.
