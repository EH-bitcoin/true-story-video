# One real shot, one change

From a **working copy** of the skill, try a 3½-second move across a photographed page. Use fresh output names. See the [source and terms](../assets/logbook/CREDITS.md).

```sh
python scripts/stage_scene.py assets/logbook/shot.json first.mp4
python scripts/review_moment.py first.mp4 --window 0 84 --out first.html
```

To compare two framings, copy the [plan](../assets/logbook/shot.json) beside the same image in a scratch folder. Replace the first X value of `xy` with -245 to hold on the detail. Render to `still.mp4`. Play both before explaining what to look for.

```sh
python scripts/review_moment.py first.mp4 --window 0 84 --alternate still.mp4 --out compare.html
```

## Cut to the actual recording

Set the scene frame rate to the source clock. Keep materials beneath the plan, with portable relative names. This example takes 48 frames of a matching 24 fps video, one drawing and exactly two seconds from a longer recording starting at 1.25 s.

```json
{
  "schema": "shot/1", "size": [720,1280], "fps": 24, "frames": 48,
  "background": "#132729",
  "layers": [
    {"file": "take.mp4", "in_frame": 10},
    {"file": "detail.png", "width": 324, "xy": [56,630], "to": [72,628],
     "ease": "smooth", "start": 17, "end": 44}
  ],
  "audio": {"file": "dry.wav", "in_sample": 60000},
  "marks": {"visible": 4, "contact": 13, "shown": 17, "spoken": 30}
}
```

- Zero-based frames, end exclusive. Up to 60 seconds, 16 layers, even output dimensions. Use a number or e.g. `"30000/1001"`. Images are single PNG, JPEG, BMP or WebP. Video plates are constant-rate MP4, MOV, MKV, WebM or AVI. Use square pixels. Prepare a separate working copy for other rates.
- Back to front, width in pixels (default canvas width), proportional height, XY at the top left, `to` on the last active frame, smooth or linear. No `to` holds. Video sound is ignored. Only `audio` supplies a guide. Offsets are counted after decoding and resampling to 48 kHz. For speech use continuous PCM. The report maps marks to output and source samples. Keep lossless stems for mastering.
- Plan + assets are editable. The MP4 is a composite. This tool positions real plates. It does not animate fingers or generate footage. For optional [graphics](direct.md#graphics-in-the-frame), toggle the layer and compare the surrounding action. Keep required notices and captions.

## Revisit the whole action

```sh
python scripts/review_moment.py take1.mp4 --window 0 48 --visible 4 --contact 13 --shown 17 --caption 16 --spoken 30 --alternate take2.mp4 --alt-window 0 48 --out choice.html
```

Mark only what was observed on the **first** source. Supply original frame numbers, including for a window that starts later. Windows are half-open and ≤20 s each, up to 16 MiB per preview. Keep the surrounding beat. Check switchable captions separately or use a subtitled review copy. No paths are embedded. The HTML contains the media itself. Treat it as private.

The offline page shuffles two edits and locks the first choice before showing timing. A single edit accepts clear, unclear or unsure. Download the note before closing. Playback and frame seeking in a browser do not prove frame accuracy or a completed viewing. The script checks media clocks. Timing flags are prompts for a comparison, never instructions to automatically delete a line.

**中文速用**　先试最可能改变导演决定的一小段。把实物照片、分层画或实拍片段放在镜头方案旁，用第一条命令试拍。对照时只改一个因素，保留同一段声音。若改的是旁白，就保留其余声音和画面，只改对应字幕。先看原速，再选、写下第一次看不清的秒点、揭晓剪点。没看过动作时不要填猜测的帧号。试听单句见[本地试听](quick-listen.md)。

## First impressions

Does the audience still have a choice to make? Does the same voice give two edits a fairer comparison? The existing windows work on their own. Turn on either option only for a specific doubt.

```sh
python scripts/review_moment.py a.mp4 --window 24 144 --alternate b.mp4 --alt-window 0 120 --before 96 72 --sound first --out look.html
```

- `--before` takes the first **withheld** source frame for each input, in input order, strictly inside each window. At 24 fps the example shows two three-second leads, then the five-second cuts. For one movie supply just one number. Lock the optional first impressions before seeing either ending. The anonymous A/B order is shuffled once and stays fixed. The report saves anonymous A/B notes in **display** order and the mapping back to inputs. The media are embedded. This is an editing exercise, never protection for a secret ending.
- `--sound first` uses the first input’s first soundtrack for both playback copies. Require two inputs and equal elapsed lengths for full windows and leads. Line up the intended action and words yourself. A matching duration cannot verify meaning or lip sync. `--sound silent` strips audio, including from the embedded media. Default `original` keeps each first track if present. Burned words remain visible. Use clean picture where needed.
- Ask what someone actually saw before asking why they preferred a cut. A choice can be blank, a lucky guess or influenced by viewing order. Capture who reviewed what separately. Unwatched motion, unplayed audio and audience response remain unverified. Review copies and exported notes are local and private.

**只看答案之前。** 用 `--before` 给每份输入各填一个原片帧号，填的是暂时不放的第一帧。首看时可以分别记下当时看懂了什么、哪里还拿不准。锁定后再放完整片段。两段等长且动作对齐时用 `--sound first` 共用第一份录音。只看画面可用 `--sound silent`。两段不等长就各留原声或静音，别拉伸表演去凑长度。只给自己试剪，不必请用户投票。
