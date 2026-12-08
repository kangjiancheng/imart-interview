# AI Agent 面试题库 · offline app

Open <https://kangjiancheng.github.io/imart-interview/> in Safari → Share → **Add to Home Screen**.
After the first open it works with no connection; when online it picks up a new version on the next open.

Built from the claude.ai artifact "AI Agent 面试题库" (`c9323029-3939-4faf-9c5b-b5d0f5494cb3`).

## Updating (for Jace and for Claude sessions)
Every change to the artifact goes here too, in the same turn:
1. Replace `source/index.html` with the artifact's current `index.html` (unchanged).
2. `python3 tools/build.py` (local fonts, home-screen app, offline service worker; see the script's notes).
3. Commit and push `main`. GitHub Pages publishes it in a few minutes.

Files: `index.html`, `sw.js`, `manifest.webmanifest`, `icon-*.png` are built — don't edit them by hand.
`fonts/` holds IBM Plex Mono (SIL Open Font License 1.1, from @fontsource/ibm-plex-mono).
