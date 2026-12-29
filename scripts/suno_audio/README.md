# Suno music → slot sound

Needs a venv with `numpy lameenc`; decode the Suno MP3 first:
`afconvert -f WAVE -d LEI16 in.mp3 in.wav`.

- `find_loop.py in.wav out.wav STEADY_FROM STEADY_TO MIN_LEN MAX_LEN [BAR_SEC]` —
  finds the seam whose 8 s spectral context matches best (lengths snapped to
  whole bars when BAR_SEC is given), fine-aligns it on the waveform and renders
  the loop with a 250 ms equal-power seam.
- `encode_gapless_mp3.py loop.wav ref.wav out.mp3` — level-matches to `ref.wav`
  (RMS of the louder half), encodes 128 kbps CBR and prepends an Info/LAME tag
  with encoder delay (576) + padding, so Chrome decodes exactly the loop's
  samples and `<audio loop>` wraps without a gap (lameenc writes no tag itself).

Dirty Money (2026-12-29): base = bg_base 25.600–88.111 s (20 bars @ ~77 BPM),
bonus = bg_bonus 24.900–72.919 s (30 bars @ 150 BPM).
