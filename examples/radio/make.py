"""Build an original teaching example from local inputs. Never downloads data or overwrites an edit."""

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np

from camera import RATE, ROOT, SIZE, Scene, audio, output_video, project

SCRIPTS = ROOT.parents[1] / "skills" / "true-story-video-open" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from build_edit_pack import build
from export_otio import export
from rebuild_cut import mux
from runtime import digest, dumps, executable, write_new


def evidence(plan):
    records = [
        dict(id="clip", title="NASA Historical Sounds · The Eagle Has Landed (extended)",
             uri=json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["radio.mp3"],
             locator="0–14.81 s of the published excerpt, both radio transmissions",
             credit="NASA", asset="archive/radio.mp3",
             rights="Historical audio used for education. Review NASA media guidelines before reuse."),
        dict(id="log", title="Apollo Lunar Surface Journal · The First Lunar Landing",
             uri="https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.landing.html",
             locator="Mission time 102:45:58 and 102:46:06", credit="NASA · Apollo Lunar Surface Journal",
             rights="Reference only. Dialogue is paraphrased in Chinese."),
        dict(id="mission", title="Apollo 11",
             uri="https://www.nasa.gov/mission/apollo-11/",
             locator="July 20, 1969 · landing on the Moon", credit="NASA",
             rights="Factual reference only. No agency endorsement."),
    ]
    claims = [
        dict(id="landing", kind="reported", sources=["mission", "log"],
             text="阿波罗十一号完成首次载人登月。登月舱着陆日为 1969 年 7 月 20 日。"),
        dict(id="call", kind="observed", sources=["clip", "log"],
             text="阿姆斯特朗向休斯敦报告静海基地和登月舱着陆。"),
        dict(id="reply", kind="observed", sources=["clip", "log"],
             text="地球上的杜克报呼号时改口，确认已收到着陆消息。"),
        dict(id="breath", kind="observed", sources=["clip", "log"],
             text="杜克打趣说这边好些人憋得脸都快青了，又能喘气了，接着致谢。"),
    ]
    refs = {"opening": ["landing", "call"], "listener": ["reply"], "call": ["call"],
            "reply": ["reply"], "breath": ["breath"]}
    shots = [
        dict(id=key, in_frame=a, out_frame=b, visual="illustration", claims=refs[key])
        for key, a, b, *_ in plan["shots"]
    ]
    return dict(schema="evidence/1", fps=plan["fps"], frames=plan["frames"],
                claims=claims, sources=records, shots=shots)


def subtitle(plan):
    def stamp(frame):
        secs, ms = divmod(round(1000 * frame / plan["fps"]), 1000)
        mins, s = divmod(secs, 60)
        h, m = divmod(mins, 60)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    return "\n".join(
        f"{j}\n{stamp(a)} --> {stamp(b)}\n{words}\n"
        for j, (a, b, words) in enumerate(plan["titles"], 1)
    )


def wav(ff, path, track):
    subprocess.run([ff, "-v", "error", "-nostdin", "-n", "-f", "f32le", "-ar", str(RATE),
                    "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", str(path)],
                   input=track.astype("<f4").tobytes(), check=True)


def main(args):
    out, assets, ff = args.output, args.assets, executable(args.ffmpeg)
    if out.exists() or out.is_symlink():
        raise ValueError("Please choose a new folder.")
    plan = project()
    a, b, levels = audio(ff, assets, plan)
    out.mkdir(parents=True)
    folder = out / "source"
    for name in ("voice", "archive", "audio", "direction", "captions", "picture"):
        (folder / name).mkdir(parents=True)
    plates = args.plates
    if not plates:
        plates = out / "plates"
        plates.mkdir()
        scene = Scene(assets, plan, levels, SIZE)
        output_video(ff, plates, scene, plan["frames"])
    for source, target in ((assets / "radio.mp3", "archive/radio.mp3"), (assets / "intro.wav", "voice/intro.wav"),
                           (ROOT / "intro.txt", "voice/intro.txt"), (ROOT / "EDIT.md", "EDIT.md"),
                           (ROOT / "CREDITS.md", "CREDITS.md"), (ROOT / "cut.json", "direction/cut.json"),
                           (ROOT / "sources.json", "direction/sources.json"), (plates / "plate.mp4", "picture/clean.mp4")):
        shutil.copyfile(source, folder / target)
    for name, wave in (("intro", a), ("mission", b), ("mix", a+b)):
        wav(ff, folder / "audio" / (name + ".wav"), wave)
    evidence_map = evidence(plan)
    write_new(folder / "evidence.json", dumps(evidence_map))
    with (folder / "shots.csv").open("x", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(["shot", "in_frame", "out_frame", "visual", "claims"])
        for s in evidence_map["shots"]:
            w.writerow([s["id"], s["in_frame"], s["out_frame"], s["visual"], " ".join(s["claims"])])
    captions = folder / "captions/zh.srt"
    write_new(captions, subtitle(plan))
    mix = folder / "audio/mix.wav"
    soft, preview = out / "radio.mp4", out / "地球这头.mp4"
    mux(ff, folder / "picture/clean.mp4", mix, captions, soft, "zho", "mul")
    mux(ff, plates / "open.mp4", mix, None, preview, None, "mul")
    subprocess.run([ff, "-v", "error", "-n", "-nostdin", "-ss", "1.0", "-i", str(soft),
                    "-frames:v", "1", str(folder / "cover.png")], check=True)
    spec = dict(schema="edit-pack/1", title=plan["title"], guide="EDIT.md", shots="shots.csv",
                picture="picture/clean.mp4", cover="cover.png", credits="CREDITS.md",
                evidence="evidence.json", visuals=["direction/cut.json"],
                captions=["captions/zh.srt"], caption_languages=["zho"], audio_language="mul",
                audio=dict(mix="audio/mix.wav", narration="audio/intro.wav", radio="audio/mission.wav"),
                voice_sources=dict(take="voice/intro.wav", spoken="voice/intro.txt"),
                extras=["direction/sources.json", "archive/radio.mp3", "timeline.otio"])
    manifest = folder / "edit-pack.json"
    write_new(manifest, dumps(spec))
    timeline = export(manifest, folder / "timeline.otio")
    result = build(soft, manifest, out / "edit.zip", ff)
    result.update(otio=timeline, master=soft.name, open_captions=preview.name,
                  open_captions_sha256=digest(preview))
    write_new(out / "report.json", dumps(result))
    print(dumps({k: result.get(k) for k in ("status", "reason", "content", "warnings")}))
    return int(result["status"] != "passed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assets", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--ffmpeg")
    cli.add_argument("--plates", type=Path, help="Only for checked pre-renders of this exact mix and cut")
    sys.exit(main(cli.parse_args()))
