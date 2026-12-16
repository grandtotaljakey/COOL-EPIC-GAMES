# COOL EPIC GAMES — Mindustry

The GitHub Pages root opens the original **Mindustry 159.7** offline web port directly. The existing `games/mindustry/` URL is unchanged, preserving local save storage. There is no launcher or second game.

## Controls and browser compatibility

- Left/right arrows rotate selected blocks counterclockwise/clockwise, using Mindustry's native two-key rotation axis.
- Mouse wheel remains the default zoom control.
- K/L replace the default left/right block-selection shortcuts, avoiding a key-binding conflict. Existing customized non-arrow shortcuts are retained.
- A one-time local settings migration sets the rotation keys without touching campaigns, maps, schematics, or other settings. The original settings are backed up in local IndexedDB. The bindings remain editable through Settings → Controls. If storage is unavailable, the game still starts.
- The browser port's font rasterizer has corrected glyph bearings, digit spacing and line heights. New profiles default to 85% UI scale on small laptop screens unless a setting already exists.

## Publish

Pages uses GitHub Actions. Every push to main packages the checksum-pinned offline release, applies the browser fixes, verifies the files, and deploys the single-game static site.

- [Original Mindustry](https://github.com/Anuken/Mindustry)
- [Published offline release](https://github.com/khoichon/mindustry-web/releases/tag/159.7)
- [Web port source](https://github.com/khoichon/mindustry-web/tree/c9709975ccdb2f230def17d286bc9b91e511c7bf)

Mindustry by Anuken and contributors. GPL-3.0. This is an unofficial distribution. The complete game is served locally from GitHub Pages, with no external runtime website embeds.
