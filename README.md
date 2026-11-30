<p align="center">
  <img src="Michael.png" alt="Iguana" width="300">
</p>

![Version](https://img.shields.io/badge/version-2.0-green)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-green.svg)](https://www.gnu.org/licenses/gpl-3.0)

### Iguana Music Player is a lightweight, minimalist music player designed to provide a smooth audio experience on Linux systems.

**Key features**:

- **No installation and no dependencies:** It runs on any Linux distribution as a single executable (AppImage) that you can carry on a USB drive and open on any computer.
- **Simple and distraction-free:** Listen to your music without internet connections, accounts or cluttered interfaces.
- **Compact interface:** A slim bar that can be placed anywhere on the screen. When you move it to the left or right edge, it turns vertical automatically.
- **Playlist that remembers you:** Your playlist, current track, position, volume and settings are restored the next time you open Iguana.

---

## Supported audio formats

Iguana accepts these audio files, both in the file picker and when you drag them into the window:

| Format | Extension |
|---|---|
| MP3 | `.mp3` |
| WAV | `.wav` |
| OGG Vorbis | `.ogg` |
| FLAC | `.flac` |
| AAC / M4A | `.m4a`, `.aac` |
| Opus | `.opus` |

Playback uses the codecs available in your system's Qt Multimedia backend (FFmpeg). In practice, all the formats above play on a standard Linux installation. Files that cannot be read are skipped and counted, so the rest of your playlist keeps working.

Iguana reads the embedded tags to show title, artist, album, year, track number, genre and cover art when the file includes them.

---

## Features

### Playback
- Play and pause, previous and next track.
- **Repeat modes:** normal (sequential), repeat playlist, repeat current track.
- **Shuffle** mode.
- Mute and unmute without losing the previous volume level.
- Real-time progress shown along the window border. Click any point on the border to jump to that moment in the track.

### Playlist
- Add files or whole folders with the **Load** button, or drag them into the window.
- Click a track to play it.
- **Reorder** tracks by dragging them within the list.
- **Remove** a track with the Delete key or the right-click menu.
- Window shows the current position as `[current/total]`.

### Information
- Click the title to cycle through metadata: title and artist, year, album, track number and genre.
- Scroll the mouse wheel over the title to change track.
- Cover art appears in a small thumbnail and enlarges on hover. While a track plays, the thumbnail glows green.

### Visual effects
Animated effects that react while music plays. Choose one from the right-click menu or cycle through them with **V**:

- Waves
- Dots
- Stars
- Rain
- Off

### Other
- **Languages:** Español, English, Français, Português, Deutsch, Italiano, Русский, 简体中文 and 日本語. Your choice is remembered.
- **Audio output:** choose the output device from the right-click menu.
- Help window with shortcuts and version information.

---

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` | Play / Pause |
| `←` / `→` | Previous / next track |
| `↑` / `↓` | Volume up / down |
| `M` | Mute / Unmute |
| `L` | Change repeat mode |
| `S` | Shuffle on / off |
| `V` | Change visual effect |
| `Delete` | Remove current track |
| `Esc` | Close Iguana |

## Mouse

| Action | Result |
|---|---|
| Click on the window border | Jump to that point in the track |
| Click on the title | Cycle metadata |
| Mouse wheel over the title | Previous / next track |
| Mouse wheel elsewhere on the window | Volume up / down |
| Drag the window | Move Iguana |
| Right-click | Menu with visual effects and audio output |
| Click the speaker icon | Mute / Unmute |

---

## Getting started

1. Download `Iguana-2.0-x86_64.AppImage` from the [Releases](../../releases) page.
2. Make it executable:
   ```bash
   chmod +x Iguana-2.0-x86_64.AppImage
   ```
   You can also right-click the file, open **Properties** and allow it to run as a program.
3. Open it by double-clicking or from the terminal:
   ```bash
   ./Iguana-2.0-x86_64.AppImage
   ```

> **Note:** On recent distributions (for example Ubuntu 22.04 and later) you may need `libfuse2` to run AppImages. If the app does not open, install it with your package manager (`sudo apt install libfuse2`) or run:
> ```bash
> ./Iguana-2.0-x86_64.AppImage --appimage-extract-and-run
> ```

### Where your settings are stored

Iguana saves its settings in `~/.config/Iguana/Iguana.conf`. Delete that file to restore the default settings.

---

## License

Iguana Music Player is free software released under the [GNU General Public License v3.0](https://www.gnu.org/licenses/gpl-3.0).