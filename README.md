# COOL EPIC GAMES

One static web library for **Mindustry** and **Endless Sky**. GitHub Actions packages the published Mindustry 159.7 offline release and compiles the pinned Endless Web open-source port. Both games are served from this same GitHub Pages site, and launched as full pages rather than external iframes.

## Publish

1. In this repository's Settings → Pages, select **GitHub Actions** as the publishing source.
2. Go to Actions → Build and deploy arcade → Run workflow on main. The workflow also runs on new pushes to main.
3. Wait for the deployment job to finish; the job outputs the live URL. The first builds may take several minutes.

The launcher uses relative paths and loads only one selected game at a time. Each game manages its own saves in browser storage. Save in the game before navigating away. The Endless Web low-memory mode is selected by default for Chromebooks.

The compiled deliverables are published as a Pages artifact, not committed as enormous generated files. No game data downloads from another origin during play. External multiplayer and remote plugin downloads are intentionally not supported.

## Upstream

- [Mindustry](https://github.com/Anuken/Mindustry), [web port source](https://github.com/khoichon/mindustry-web/tree/c9709975ccdb2f230def17d286bc9b91e511c7bf), [published offline release](https://github.com/khoichon/mindustry-web/releases/tag/159.7), GPL-3.0.
- [Endless Sky](https://github.com/endless-sky/endless-sky), [Endless Web source](https://github.com/thomasballinger/endless-web/tree/6fd79fbe1a32db2879e8a83309dca12810133172), GPL-3.0-or-later; art and sounds have separate licenses as described in upstream's copyright file.
- Game content and branding belong to their respective authors. This is an unofficial non-commercial library.

The deployment includes licenses and attribution. The site is intended for single-player use; WebGL2 and persistent browser storage are required. School or managed-device network and browser policies may restrict access or performance.
