# 地球这头 · The reply from Earth

A 23-second companion study at 1080 × 1920, 24 fps. A present-day Mandarin narrator invites the listener into an actual radio exchange. The image changes speaker with the radio. The speaker on Earth stumbles over a place name, starts again and makes a joke. There is no added music or simulated mission dialogue.

This **optional** example lives outside the installable skill. The portable Apollo launch and logbook exercises do not need these dependencies. No recordings, fonts, generated video or planetary textures for this third example are committed here.

## Recreate a cut locally

1. Review [credit and use notes](CREDITS.md) and [the local filenames and sources](sources.json). Obtain the credited files you have permission to use in an empty input folder. Add IBM Plex Mono Medium as `IBMPlexMono-Medium.ttf` and a permitted `intro.wav` for [the Chinese introduction](intro.txt). The 15-second source is the extended landing exchange. A launch countdown would be a different story.
2. In an isolated development environment use NumPy, Pillow with variable font support, ModernGL with a working standalone OpenGL 3.3 context, and FFmpeg. The renderer does not contact any hosted service. The tested context was a local Windows NVIDIA driver. Additional systems require independent tests.
3. Listen to the entire dry recording. The study places the intro at frame 1 and the radio at frame 189. Change [cut.json](cut.json) for a different voice. Update the full duration, shot intervals and caption timings as a set. The script refuses an intro that would collide with the primary recording. Shot tuples describe the name, in and exclusive out frame, Earth flag, camera start, camera end and light direction. Each camera has centre x and y, radius, yaw, pitch and roll. The last three are degrees. Adjust type in [camera.py](camera.py) and shading in [world.frag](world.frag).
4. From the repository root run `python examples/radio/make.py PATH_TO_INPUTS NEW_OUTPUT`. Pass `--ffmpeg PATH` if needed. Do not use `--plates` for changed cuts. This switch is only for pre-rendered `plate.mp4` and `open.mp4` from the exact same sources, timings and code.
5. Review the Chinese open-caption preview and separately pair `radio.mp4` with `edit.zip`. The ZIP carries clean dialogue-free picture, two aligned stems, a mix, the original takes, an SRT, a cut-only OTIO, evidence and credits. The actual 3D scene requires this repository and the source maps. A viewer can change dialogue subtitles or the mix without graphics tools. See [编辑说明](EDIT.md).

## 本次取舍

普通话导语要把听众的注意力引向地名。初次试听，1 号里的“着陆”读音不稳，2 号里的“报告”被断成了两个单字。改稿时把两处都换掉了。最后的一句“你听地球这头是怎么回的”把注意力交还原声。字幕在说话人改口时分两次揭开地名。两条分轨没有重叠。波形来自档案实际音量。示意图采用不同年代的测绘资料，不能拿来判断当晚的光照、云层或飞行轨迹。

这部片用于核对流程。可选字幕版才是剪辑 ZIP 绑定的母片。直接入画的中文字幕另渲一版，便于手机试映。剪辑包内的画面已经含有片名、说话人身份、波形和示意标签。
