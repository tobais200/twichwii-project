# TwitchWii
Unofficial Twitch client for the Nintendo Wii (homebrew). Browse live streams, categories and channels, watch live streams and recent VODs, play a channel's most popular clips, and use live chat (read anonymously, or write when signed in) directly from the Wii with a Twitch-style interface. Active channel polls appear at the top of the live chat (read-only); you pick an option with the D-Pad and open a QR code with A to vote on twitch.tv from your phone — the Wii does not vote. Installs as a Wii Menu channel (WAD) or a Homebrew Channel app.

## What's new in v1.3

Performance and stability release (no new screens).

- **Smoother video (30 fps first):** the player now reads each variant's `FRAME-RATE` and prefers 30 fps over 60 fps at the same height (360p30 beats 360p60; 270p30 beats 360p60). In companion **proxy** mode the server now also offers a 160p fallback (`variants=1`, backward compatible with older apps/servers), so the app can drop to 160p when the console can't keep up.
- **Lighter decoding:** the H.264 deblocking (loop) filter is skipped from 240p up (360p/270p) and restored on 160p.
- **TwitchWii playback fluency and recovery:** video thread priority raised, a frame-store timeout, a picture-lock with starvation fallback, quality drop after 8 s of heavy dropping, tighter network timeouts, a watchdog that restarts stalled/frozen playback with back-off, and automatic master-playlist reload. Mid-stream the demuxer is reopened every ~90 segments (only with a healthy buffer) to stop a slow memory leak.
- **Chat:** animated emotes freeze while the video is struggling (not during the first seconds or right after closing a QR) and resume when it recovers. Polling is paused when the chat column is hidden.
- **Companion server:** the transcoder now outputs Baseline profile, level 3.0, no B-frames (more compatible and cheaper to decode); `ffmpeg` children are cleaned up on SIGTERM as well as Ctrl+C; a single `Cache-Control` header is sent.
- **Classic Wii cursor:** the on-screen pointer is now the familiar white Wii hand (with the light-blue player-1 outline) instead of the purple arrow. Same size and pointing tip in 4:3 and 16:9.
- Version 1.3 in `meta.xml` and the on-screen version.

## What's new in v1.2

- **Clips:** on a channel page, open **Clips** to browse that channel's most popular clips (periods: 24 hours, 7 days, 30 days, or all time). The list is paged with + / −. A on a card plays it immediately. B returns to the clips list.
- **Channel VODs:** the channel page keeps the **Videos recientes** row of up to four recent videos (thumbnail, title, duration and how long ago it was published). A on a card starts that VOD from the beginning (there is no seek or resume). B returns to the channel page.
- **Polls:** while you watch a live stream with the chat column visible, an active Twitch poll is shown at the top of the chat, using at most the upper third of the screen. Up to four options are listed, with a `v 1/5` (or ▼) indicator when there are more; you can scroll. The hint **Tocá A para votar** appears under the overlay. D-Pad selects an option; A opens a QR code so you can finish the vote on twitch.tv from your phone. The overlay hides itself when the poll ends. Clips and VODs have no chat or poll.
- **Watching clips or VODs:** + shows a toast ("Los clips no tienen chat." / "Los VODs no tienen chat.") and does not open the chat or poll view. Follow, Subscribe and write-in-chat are hidden and ignored. A toggles the on-screen bar; Left/Right change volume; B goes back.

## License

This project is licensed under the [GNU General Public License v3.0](LICENSE).

FFmpeg and the other vendored libraries keep their own licenses; see `wii-client/licenses/`. FFmpeg is licensed under the GNU Lesser General Public License v2.1.

Intro music: Claude Debussy, *Rêverie* (arr. soprano saxophone and piano), performed by David Hernando Vitores (2015), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Claude_Debussy_-_R%C3%AAverie_-_Arr_for_Soprano_saxophone_and_piano_-_David_Hernando_Vitores.ogg).

## Companion server (optional)

The app works without a PC server (it can talk to Twitch over HTTPS). To use HTTP proxy or transcoded playback, run `server/twitchwii_server.py` on a computer on the same network and enter that PC's IP address in Settings. See `server/README.md` for options. Tokens and Helix client secrets are optional and are read from command-line flags or environment variables; they are not stored in the repository.

## Languages

The interface is available in 11 languages: English, Spanish (Español), French (Français), German (Deutsch), Italian (Italiano), Dutch (Nederlands), Portuguese – Brazil (Português), Japanese (日本語), Simplified Chinese (简体中文), Traditional Chinese (繁體中文) and Korean (한국어).

- The language is picked automatically from the Wii system language (Spanish, French, German, Italian, Dutch, Japanese, Simplified Chinese, Traditional Chinese and Korean map directly; any other console language falls back to English). Portuguese can be chosen manually.
- It can be changed at any time in **Settings → Interface language** (also reachable with the Classic and GameCube controllers); each language is listed under its own name.
- The choice is saved on the SD card (or USB) next to the account configuration, in `idioma-interfaz.txt`. The stream language filter (`idioma.txt`) is separate.
- All strings live in one table (`wii-client/source/i18n_table.c`, generated by `wii-client/tools/i18n/gen.py`); translations were written without native review, so corrections are welcome.

### CJK font

The built-in UI font only covers Latin characters, so Japanese, Chinese and Korean use a tiny bitmap subset of **Noto Sans CJK** (Regular and Bold; Copyright Google / Adobe, licensed under the [SIL Open Font License 1.1](wii-client/licenses/NotoSansCJK-OFL-1.1.txt)). Only the glyphs actually used by the JA/ZH/KO string tables and the language names are rasterised (4-bit alpha, at the UI font sizes, `wii-client/tools/i18n/gen_cjk.py`) and stored zlib-compressed; the set for a language is inflated into memory only while that language is active, and freed when you switch to a Latin one.

Limitation: only UI text is covered. Twitch stream titles, chat messages and channel names written in Japanese, Chinese or Korean can still show missing glyphs.
