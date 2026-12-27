# Cursor Studio for Omarchy

Search cursor themes, try different sizes against dark and light backgrounds, then press **Enter** to apply. Cursor Studio runs as an on-demand overlay inside Omarchy Shell. It supports English and Arabic.

![Cursor Studio on a fresh installation, with all curated previews visible](preview.png)

## Install

Tested on Omarchy 4.6.3 with Hyprland 0.57.2 and Python 3.14. Requires the Omarchy shell, Python 3.14 with zstd support, hyprctl, GSettings with the GNOME desktop interface schema, and curl for optional downloads. No Python packages, package manager or administrator privileges are needed.

Review the code first. Omarchy plugins run with your user permissions.

```bash
omarchy plugin add https://github.com/ahmed-zekry/omarchy-cursor-picker.git --enable
```

Open the overlay directly at any time with this command.

```bash
omarchy-shell shell summon io.github.ahmed-zekry.cursor-picker '{}'
```

### Add the Super + Space menu entry

Run once to add **Appearance → Cursor Studio** to your personal Omarchy menu. This step is optional. It inserts one named entry into `~/.config/omarchy/extensions/omarchy-menu.jsonc` and preserves the other entries and comments. The plugin installer does not run this command for you.

```bash
python3 -IB ~/.config/omarchy/plugins/io.github.ahmed-zekry.cursor-picker/picker.py menu-add
omarchy menu refresh
```

Existing installations can run the same menu-add command again to update the menu label to Cursor Studio after upgrading from 1.0.1. The plugin ID, settings and repository URL are stable.

## Use

Press **Super + Space**, search for **Cursor Studio**, and open it.

1. Type a theme name or move with **↑** and **↓**. Click a row or press **Enter**. Previews for all 21 curated themes work immediately, even for themes that have never been downloaded.
2. Choose a size with the arrow keys or mouse. The preview uses a static frame from the actual theme, scaled to illustrate the selected size. Available shapes vary. Desktop scaling and the sizes supplied by the theme can affect the final result. If the theme is unavailable locally, choose a size, select **Download**, and confirm. Your size preference is retained when you return to the preview.
   ![Hackneyed at 48 pixels in the Cursor Studio size view](docs/size-preview.png)

3. Press **Enter** or click **Apply**. Reopen applications that still show the previous cursor.

**Esc** goes back, clears a search or closes the overlay. **Ctrl+D** opens the download-all confirmation when packs are missing. **Ctrl+R** opens Restore after your first change. Restore returns to the cursor and size used before that change.

The first 21 entries are curated. Other detected local Xcursor themes follow. Detection looks for a readable `cursors/left_ptr` in the user's icon directories and system icon directories. Simple theme IDs with letters, digits, periods, underscores, plus and minus signs are supported. The list is limited to 256 entries. Hyprcursor-only themes without Xcursor files are outside this release.

## Downloads and privacy

- **Installed** uses an existing theme. **Offline** uses a saved pack and unpacks it only when applied. **Download** asks before contacting a source. No network requests run at startup or while searching. The plugin includes lightweight static preview images for every curated theme.
- **Download all** prepares 21 choices for offline use, including copies of installed favorites from the collection. A download may include several variants. It can take a few minutes. A failed source leaves completed downloads available.
- [Source credits](CREDITS.md) and [pinned checksums](sources.json) document the downloads. The helper reads cursor data from HTTPS archives, including several Arch archives, without installing packages or running downloaded code. If the archive changes, the plugin rejects it. Report a stale download link with its theme name.
- Local installs go into `~/.local/share/icons`. Personal packs are in `~/.local/share/cursor-picker/packs`. Previews for installed or saved themes are generated in `~/.cache/cursor-picker/previews`. These paths follow XDG data and cache settings.
- The previous cursor is saved under `~/.local/share/io.github.ahmed-zekry.cursor-picker`. Apply updates the desktop cursor theme and size through GSettings, calls Hyprland, and maintains a marked block in `~/.config/hypr/autostart.lua` for the next login. Symlinked configuration files and conflicting legacy settings require manual review.

## Remove

To revert your selection, choose **Restore** before removal or run the first helper command below. Omit it to keep your current theme. The second helper removes the exact menu entry added above.

```bash
plugin="$HOME/.config/omarchy/plugins/io.github.ahmed-zekry.cursor-picker"
python3 -IB "$plugin/picker.py" restore
python3 -IB "$plugin/picker.py" menu-remove
omarchy menu refresh
omarchy plugin remove io.github.ahmed-zekry.cursor-picker
```

The uninstaller leaves cursor themes, offline packs and previews in your account. Other tools may use these files. You can remove unneeded packs and thumbnails manually. Keep any theme still selected in your desktop settings.

## Development

```bash
omarchy plugin validate .
qmllint -I "$OMARCHY_PATH/shell" *.qml
python3 -B -m unittest discover -s tests
```

For troubleshooting, run `python3 -IB picker.py list` from the plugin directory. If Apply fails, check for conflicting settings in the marked cursor block or a symlinked autostart file. The helper logs failures to standard error.

## License

[MIT](LICENSE) for the plugin. See [credits](CREDITS.md) for the preview artwork and third-party themes.
