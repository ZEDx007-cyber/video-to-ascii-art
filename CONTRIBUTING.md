# Contributing

Thanks for trying Video to ASCII Art. Issues and pull requests are welcome.

## Run it locally

1. Put your own clip beside `ascii_video.py` and name it `video.mp4`
   (it is git-ignored, so your clip is never committed).
2. Install the libraries once: `py -m pip install -r requirements.txt`
3. Play it in the terminal: `py ascii_video.py`
   Or save the ASCII video: `py ascii_video.py --mode save`

## Pull requests

- Keep changes small and focused, and say what you tested.
- Do not commit video files — sample output changes should be described,
  not uploaded, unless the maintainer asks for them.
- Match the existing style: plain Python, no new dependencies without
  a clear reason.
