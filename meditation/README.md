# Sthira

A guided meditation app built from Indian, Chinese and Japanese source texts. *Sthira* means steady: it is the first
word of Patañjali's definition of the seat (Yoga Sūtra II.46).

- **Any length** from 3 to 120 minutes. The sitting is rebuilt for the time chosen: which lines are spoken, and how long the silences are.
- **Two voices**, a woman's and a man's, recorded in advance with the open Kokoro-82M model (Apache-2.0).
- **Three levels of guidance**: full, sparse, bells only.
- **Five week-long paths** and four single practices: 39 sittings, each with a teaching, a quoted source, and one thing to do off the cushion.
- **Two series to listen to**, with the full text on the page: *Vipassanā*, a course in twelve lessons, and *Those Who Sat*, twelve lives from the Upaniṣads to 1896. A talk remembers where it was stopped.

| Path | Main sources |
| --- | --- |
| The Breath Discourse | Majjhima Nikāya 118, 10, 62, 140; Aṅguttara 5.28, 6.19; Visuddhimagga VIII |
| The Eight Limbs, Inward | Yoga Sūtra with Vyāsa; Haṭha Yoga Pradīpikā IV; Vijñāna Bhairava 39 |
| Who Is Looking? | Dṛg-Dṛśya-Viveka; Taittirīya, Bṛhadāraṇyaka and Māṇḍūkya Upaniṣads; Gauḍapāda; Ramana Maharshi; Bhagavad Gītā VI |
| The Gaps | Vijñāna Bhairava |
| Sitting and Forgetting | Zhiyi, Xiao Zhiguan; Zhuangzi 4 and 6; Zuowanglun; Fukanzazengi |
| Vipassanā, the course | Majjhima 10 and 24; Saṁyutta 22, 35, 46, 55, 56; Aṅguttara 4, 6, 10; Visuddhimagga XVIII–XXII; Mahāsi Sayadaw; Anālayo; Braun; Houtman; Lindahl et al. 2017 |
| Those Who Sat | Bṛhadāraṇyaka Upaniṣad; Ācārāṅga Sūtra; Majjhima 26, 36, 44; Therīgāthā; Shiji 63; Maas; Taishō 2050, 2060, 2076, 2092; Life of Milarepa; Tenzo Kyōkun; Lallā-Vākyāni; Godman on Ramana |

## Layout

- `content/*.txt`: everything that is said or read. A spoken line is `level weight | text`. Level 1 is always spoken, 2 and 3 only
  when the sitting is long enough. The weight decides how much of the free silence follows the line. `B` is a bell stroke.
  In a talk (`@series`) a line is `P | paragraph`, `H | heading`, which is shown but not spoken, or `Q seconds` of quiet. Paragraphs after
  a heading are a short practice and are read at the pace of a sitting.
- Claims in the talks: every quotation in a `quote:` line is word for word from the translation named under it. Lines inside a story are
  retold from the source in plain English. Where history and legend part, the story says so and the `known:` line sums it up.
- `tools/render_voice.py`: speaks the lines (Python 3.12, `kokoro`). `tools/pack.py`: turns them into MP3 frames and writes `app/sessions.json`.
- `tools/test_plan.js`: checks that every sitting at every length adds up exactly.
- `app/`: the app, plain files with no build step.

## Run it

    cd app && python3 -m http.server 8000

## Change a line or add a sitting

Edit `content/`, then:

    for v in af_heart am_michael; do python tools/render_voice.py /tmp/wav $v 0 1; done
    python tools/pack.py /tmp/wav && node tools/test_plan.js

Each recorder can grow to about 4 GB of memory, so run no more than three at once on a 16 GB machine.
`render_voice.py` skips clips that already exist, so delete the WAV of a line whose text you changed. `pack.py /tmp/wav vip-3 dao-1`
encodes only those two and leaves every other file as it is. Pronunciations of names are in the `SAY` table of `render_voice.py`.

## How the audio works

Every clip is stored as MP3 frames of exactly 144 bytes (24 ms) that do not depend on each other. The app joins speech,
bell and near-silent room tone into one file of the chosen length and gives it to one `<audio>` element. That is why it is
built to keep playing with the phone locked, and why a sitting can be saved as a normal MP3.
