# Video to ASCII Art — VS Code Terminal

This project converts `video.mp4` into moving ASCII art and plays it in the
VS Code terminal. You do not need an ASCII file first — the Python script
creates the ASCII art from your MP4.

![ASCII art preview](preview.png)

A sample result is included as `ascii_output.mp4`. The source clip
is not in this repository — add your own `video.mp4` beside the
script (it is git-ignored, so your clip stays on your computer).

## Run it in VS Code on Windows

1. Unzip the project and keep these files together in one folder:
   - `ascii_video.py`
   - `requirements.txt`
   - `video.mp4` (your clip)
2. Open that folder in VS Code: **File → Open Folder**.
3. Open the terminal: **Terminal → New Terminal**.
4. Install the libraries once:

   ```powershell
   py -m pip install -r requirements.txt
   ```

5. Maximise the terminal panel (the maximise-panel icon at the top-right of
   the panel). A bigger terminal = more ASCII detail. Reducing the terminal
   font size in Settings (`terminal.integrated.fontSize`) also helps.
6. Run it:

   ```powershell
   py ascii_video.py
   ```

The ASCII video plays in the terminal. Press `Ctrl+C` to stop.

## New-window horizontal run

Double-click `run_ascii_video.bat` to open a new window and create the
horizontal (landscape) output without terminal playback. The input is read from
`video.mp4` beside the script, and the saved output is written to
`ascii_output.mp4` in the same folder.

The launcher runs saved-video conversion only. To use the horizontal mode
manually:

```powershell
py ascii_video.py --mode save --horizontal --width 120
```

## Useful variations

```powershell
# Force a wider, more detailed picture (needs a big terminal / small font)
py ascii_video.py --width 100

# Coloured characters instead of black-and-white
py ascii_video.py --color

# Use a differently named clip
py ascii_video.py my_clip.mp4

# If the picture looks like a negative
py ascii_video.py --invert

# Optional: also save it as ascii_output.mp4
py ascii_video.py --mode both
```

## Notes

- Terminal playback has no sound.
- To use another clip later, replace `video.mp4` or pass the new file name.
- If `py` is not recognised, try `python` instead of `py` in every command.

## Licence

MIT — use it, change it, and build on it. See [LICENSE](LICENSE).
