# Roadmap

This is the plan for Cursor Studio. Released work is listed in the [changelog](CHANGELOG.md). Planned items can change order or scope before they ship.

## Released

| Version | Theme | Features |
| --- | --- | --- |
| 1.0 | Native overlay | Omarchy Shell overlay, menu entry, real cursor previews, size selection, search, verified downloads, offline packs, Restore, English and Arabic |
| 1.1 | Browsing | Grid and list views, families, previews before download, favorites, recent selections, remembered sizes, left-handed filter. Shipped as part of 1.2.0 |
| 1.2 | Trials and matching | Ten-second desktop trials with automatic rollback, cursor and size assignments per Omarchy theme, light and dark defaults |
| 1.3 | Expanded gallery | 122 choices from 22 cursor projects, every published accent, 24 left-handed variants, zip releases |
| 1.4 | Theme management | Tint first in the collection and a one-step match of every Omarchy theme with its Tint colorway, import from an archive or an `https://` link, removal of imported themes, settings export and import, Hyprcursor support, X11 applications follow the applied cursor |

## Now: stabilize 1.4

Fixes ship as 1.4.x from `main`.

- Watch for download sources that move or change. A changed archive fails its checksum and is rejected.
- Decide whether downloaded packs of retired themes (Breeze, Material, Quintom, Sunity) stay listed as Offline. Today only installed copies stay listed.
- A new Tint release needs its 144 sources and checksums in `sources.json` and its previews regenerated.
- A top-bar shortcut that opens the overlay was left out of 1.4: Omarchy places a plugin’s bar widget automatically on enable, so it could not be optional. A prototype is on `feature/1.4-bar-shortcut`.

### Known limit: X11 applications and the cursor

Found on 2026-12-29 and 2026-12-30 while testing a cursor theme in real applications. Issue 1 is fixed. Of issue 2,
steps 1, 2 and 4 are done. Steps 3 and 5 were dropped on 2026-12-30: the plugin will not edit `~/.bash_profile`. What
remains is accepted as a known limit: an X11 application started from the launcher shows the chosen theme at the
size the shell read when it started.

1. **Fixed: importing drops a theme's fallback.** `import_index()` in `library.py` rewrites the theme's `index.theme` without its
   `Inherits=` line. A cursor name the theme lacks then has no theme to fall back to. Keep the original `Inherits=` value
   when it names a theme, and keep recognising such a folder as imported.
2. **X11 applications show a stale cursor.** Measured in Steam, which runs under XWayland, with the desktop cursor set
   to another theme at 32 px. Two independent faults, both outside the theme:

   - **XWayland's default cursor is never refreshed.** It still held the arrow of the theme that was active at login
     (cursor serial 2 of the session, 36 px). X shows it wherever a window has not set a cursor of its own, such as
     Steam's menu bar when entered from outside. `hyprctl setcursor` does not replace it.
   - **Applications are started with stale `XCURSOR_THEME` and `XCURSOR_SIZE`.** `hyprctl setcursor` updates neither
     variable in Hyprland. Omarchy's default config sets `XCURSOR_SIZE=24` at login, whatever size is chosen. Steam
     therefore loaded 24 px cursors. A stale theme name is harmless only while that theme is not installed, because
     the lookup then falls back to `~/.local/share/icons/default`, which the plugin already points at the current
     theme.

   Applications started from the Omarchy launcher do not take these variables from Hyprland. The launcher runs inside
   the shell process and each application inherits the shell's copy, made when the shell started. Neither the shell
   nor the supervisor that restarts it can be updated while running.

   **Confirmed by measurement**, reading the cursor images from the X server while moving through Steam:

   | Step | Menu bar on entry | Content area |
   | --- | --- | --- |
   | Before | stale theme, 36 px | current theme, 24 px |
   | After `xsetroot -xcf <theme>/cursors/left_ptr <size>` | current theme, 32 px | current theme, 24 px |
   | Also `hl.env("XCURSOR_THEME", …)` and `hl.env("XCURSOR_SIZE", …)` through `hyprctl eval`, Steam started from the launcher | current theme, 32 px | current theme, 24 px; Steam still received the stale variables |
   | The same, Steam started by Hyprland | current theme, 32 px | current theme, 32 px; all 44 readings |

   **Proposed solution.** Every step takes the theme name and size as arguments and names no particular theme.

   When a cursor is applied:

   1. Done. Run `xsetroot -xcf` with the theme's `left_ptr` file and the size. Skip it when `xsetroot` or the file is
      missing. Confirmed.
   2. Done. Set `XCURSOR_THEME`, `XCURSOR_SIZE`, `HYPRCURSOR_THEME` and `HYPRCURSOR_SIZE` in Hyprland with `hl.env` through
      `hyprctl eval`. This covers applications that Hyprland starts, such as those on key bindings. Confirmed for the
      two `XCURSOR` variables.
   3. Write the same four variables to a small file in the plugin's data folder.

   At login:

   4. Done in the plugin's own login script, which Omarchy runs from `hooks/post-boot.d`: it sets the four variables
      with `hl.env` and runs `xsetroot` after applying the cursor. The plugin no longer edits `hypr/autostart.lua`, so
      the earlier idea of a managed block there does not apply. The hook runs after the shell has started, so the
      launcher still hands out the values the shell read at start. Only step 5 fixes that. Tested at a real
      login on 2026-12-30: the cursor and its size came back, and Steam started from the launcher showed the chosen
      theme.

   For applications started from the launcher, without logging out:

   5. Offer one opt-in line in `~/.bash_profile` that sources the file from step 3. The launcher starts every
      application through a login shell (`bash -lc`), so the line takes effect on the next launch. Confirmed in a
      throwaway home with the launcher's exact command; it adds no measurable start-up time. It edits a file the user
      owns, so it needs consent, must be removed on reset and uninstall, and must leave the file untouched when
      declined. Without it, launcher-started X11 applications are correct from the next login until the cursor is
      changed again.

   Limits that remain: an X11 application that is already running keeps the size it read at launch, and step 5
   depends on Omarchy's launcher keeping its login shell.

   **A config reload resets the two size variables.** Measured on 2026-12-30: with `XCURSOR_SIZE` set to 32 through
   `hyprctl eval`, `hyprctl reload` put it back to 24, because Omarchy's default `envs.lua` sets `XCURSOR_SIZE` and
   `HYPRCURSOR_SIZE` to 24 each time the config is read. Omarchy reloads Hyprland on every theme change, and Hyprland
   reloads when a config file is saved. The two theme variables are not in the config and keep their values. Until the
   next Apply or login, an X11 application that Hyprland starts then shows the chosen theme at 24 px. The desktop
   cursor is not affected. A fix for 1.4.x: set the variables again when Hyprland reports that its config was
   reloaded.

   **Alternatives examined and not chosen:**

   - *X resources (`Xcursor.theme`, `Xcursor.size`) or XSETTINGS.* libXcursor and Steam follow the variables when they
     are set, so these cannot override a stale value. `xrdb` and `xsettingsd` are also not part of Omarchy.
   - *The systemd user environment.* uwsm starts applications as scopes, which inherit the caller's environment, not
     the manager's.
   - *`~/.config/uwsm/env.d/`.* Supported, but read only at login, and Omarchy's `hl.env` for the size overrides it.
   - *Restarting the shell on every change.* It closes the plugin's own overlay and the bar, and whether the new
     shell receives fresh values was not tested.
   - *A wrapper earlier in `PATH` for `uwsm-app`.* It would intercept every launch on the system.

   Worth reporting to Omarchy separately: the launcher hands applications cursor variables that the desktop no longer
   uses.

## Later: 1.5 customization

- Profiles that switch a set of preferences together.
- Side-by-side comparison of two cursors.
- Animated previews.
- Accent colors, where a theme's license permits modification.

## Not planned

- Bundling installable cursor files in the repository. Themes are downloaded from pinned upstream releases and keep their own licenses.
- Running installers, package builds or other downloaded code.
- Changes that need administrator privileges.
