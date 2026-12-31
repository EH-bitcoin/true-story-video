# 2.0.0-rc.5.2 · Chinese narrative and editing

[中文试用](../skills/true-story-video-open/START-HERE.zh-CN.md) · [English](../skills/true-story-video-open/START-HERE.md) · [Verified scope](../tests/RC5-2-VERIFICATION.md)

Choose one archive. Check its SHA-256 against the separate manifest. Extract into an empty directory.

| Intended use | File | Directory |
|---|---|---|
| New installation or local file reader | true-story-video-open-2.0.0-rc.5.2.zip | true-story-video-open |
| Keep an earlier installation available | true-story-video-open-rc5-2-2.0.0-rc.5.2.zip | true-story-video-open-rc5-2 |

Read `metadata.version` in SKILL.md. A file-reading agent can use the exact path. For a skill-aware client, place the extracted folder in its installation directory and refresh discovery. Use the preview by its full name. The client-specific hint disables implicit selection in Codex. Check selection in other clients.

> 使用 $true-story-video-open-rc5-2，自己找一件想拍的真事，先讲一小段，带我去核对最值得讲的那个细节。先不做视频。

中文稿件也可直接委托局部润色。锁定原话或范围时请在委托中注明。

只想再来一批时直接说“再来一批”。全新窗口默认没有选题史。要跨窗口排重，给一份明确的题意清单，或为每个账号单独指定一个本地记录文件并同意记入后续交付。可以只提供简表，不必开放成片或工作目录。先查[边界](../skills/true-story-video-open/references/topics.md)，再看[命令](../skills/true-story-video-open/references/register.md)。

## Build or install from this checkout

```sh
python -B tools/package_open.py dist/true-story-video-open-2.0.0-rc.5.2.zip
python -B tools/package_preview.py dist/true-story-video-open-rc5-2-2.0.0-rc.5.2.zip
python -B tools/install_preview.py dist/true-story-video-open-2.0.0-rc.5.2.zip --parent PATH_TO_EXISTING_SKILLS_FOLDER
```

The installer verifies the canonical archive against the checkout, writes a new preview folder and refuses an existing destination. There is no dependency on another installed skill. No setup command reads a catalogue or personal projects.

## Roll back

Remove only the preview directory you added and return to the previous explicitly named version. Stop or remove any private project instruction pointing to the preview or its register. Keep your working files, older release and consented records separate. Disable a register if appropriate. Back it up privately before intentionally clearing records. No previous release needs to understand the new register. There is no automatic migration or publishing step.
