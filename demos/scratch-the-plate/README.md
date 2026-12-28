# Scratch the Plate

[**Play in your browser**](https://donaldtuttle.github.io/HME/scratch-the-plate/) · [Single-file edition](standalone.html) · [MIDI and hardware ideas](#midi-and-hardware-ideas)

Nine synth waves share one memory field. Scratch out a corner and listen. Erase the same number of cells at random and the result can sound surprisingly different.

## Try it in 30 seconds

1. Press **Play**. Choose **FM bell** or tap the middle of the plate.
2. With **Roomy** selected, press **90%**. The orange waveform should still track the grey reference closely.
3. Drag back and forth across the selected square. A deep scratch can erase information that scattered holes leave intact.
4. Tap **Heal**, then **Walk all nine**. Switch between **Roomy** and **Crammed** to hear the effect of overlap alone.

The arpeggiator repeats 16 fixed steps. The rebuilt waves change the tone of each note. Audio starts on a tap, and the scope and level meter let you check the signal. Physical iPhone playback, including silent mode, still needs verification.

## What survived?

Mean absolute waveform match across nine sounds, as a percentage. The masks are random and independent of the audio. Values are rounded.

| Tile spacing | Intact | 50% erased | 80% | 90% | 95% | 98% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Roomy · 64 cells | 100 | 100 | 100 | 100 | 99.69 | 91.21 |
| Overlapping · 40 cells | 96.59 | 95.27 | 88.54 | 66.97 | 35.76 | 22.74 |
| Crammed · 24 cells | 89.66 | 87.20 | 75.93 | 48.36 | 21.76 | 16.30 |

Each intact plate is read once. For each nonzero damage level, [measure.js](tools/measure.js) applies 40 masks to each plate and evaluates all nine waves per mask. The sequence starts at seed 12345. In the Roomy 90% condition the lowest individual match was 99.89% even though the mean rounds to 100%. At 98% damage the Roomy mean still looks high, but one match fell to 5.54%.

The score compares waveform shapes up to a global sign. Two original sounds already score about 93% against one another. A high score alone cannot establish sound identity or perceptual equivalence.

## How it works

[HME 3.1.0 at ef3a262](https://github.com/donaldtuttle/HME/tree/ef3a262f0587c447dfc82a4a7e750817d6804f0e) wrote three 192 × 192 fields with the Hann taper off. Each input is a zero-mean, unit-length wave of 64 samples. For this configuration the Fourier transforms reduce to a product grid.

```text
P = ifft2(outer(fft(v), conj(fft(v))))
P[a,b] = v[a] * v[(-b) mod 64]
```

Each tile takes 4,096 cells for 64 samples. Scattered erasures leave many products involving each sample. Overlapping tiles add products from other waves, so even the intact field can produce a different sound.

The browser knows the tile positions and which cells survived. Its custom reader reverses the column indexing, averages mirrored observations and fits a rank-one model with two starting points. It never reads masked values or consults the HME ledger. After the fit, the stored reference sets the polarity for display and playback and supplies the comparison score. The absolute dot product approximates cosine similarity because the unit references are rounded to five decimal places.

Web Audio turns the recovered samples into a periodic oscillator for each note. WebGL shades the surface with a canvas fallback. The app runs locally, with optional Barlow fonts from Google Fonts and a system font fallback.

## Run and verify

Download [standalone.html](standalone.html) and open it in a browser, or run the following from this directory and visit [localhost:8000](http://localhost:8000/).

```sh
python -m http.server 8000
```

The hosted [index.html](index.html) fetches [plates.json](plates.json) over HTTP. The JSON contains one record with the names and references followed by three records with tile centres, the measured means and base64-encoded, little-endian signed 16-bit fields in row-major order. Each field is scaled to a peak magnitude of 32767.

To check the shipped files with Node 22 or newer, run `node --test tools/check.test.cjs`. The tests check build parity, the intact means, independence from erased values, and silence after a complete erase.

To reproduce the data with Python 3.10+, NumPy, the [HME package](../../README.md#quick-start) and Node installed, run these commands in order.

```sh
python tools/build_plates.py
node tools/measure.js
python tools/make_standalone.py
node --test tools/check.test.cjs
```

For page-only edits, change `index.html` and run the last two commands. If the reader changes, rerun the measurements too. The measurement script locates the reader between `function read(` and `function decode(`. Keep the audio unlock inside the Play handler.

## MIDI and hardware ideas

These are proposed experiments. The current app uses Web Audio and requests no MIDI access.

- **MIDI IN** — Play the selected wave from a keyboard, use pads to select tiles, and follow a drum machine’s clock and transport. Keep local playback available when [Web MIDI](https://developer.mozilla.org/en-US/docs/Web/API/Web_MIDI_API) is unavailable or permission is denied.
- **MIDI OUT** — Send notes and velocity on a selected channel. Map a waveform measurement such as harmonic brightness to a user-selected CC. Keep MIDI Thru off by default, release held notes on stop or disconnect, and provide a Panic button. The external synth supplies its own tone.
- **Generative mode** — Record a short phrase and lock the downbeat. Use the pattern of surviving cells to vary the other steps within a chosen scale. Save the phrase, mask and seed together so the same performance can be recalled.
- **Desktop instrument** — Try nine pads, a touch surface, Damage and Density knobs, and a Heal button. Test a MIDI-only prototype against the browser first. A version that plays the recovered waveforms itself would also need an audio engine and output.

## License

The [repository evaluation license](../../LICENSE) applies. The hosted page contains the example data and the browser reader. The Python HME engine is separate.
