"""Black-box, isolated release checks. All people, places and events below are synthetic."""

import concurrent.futures as cf
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from package_open import NAME, build

SOURCE = "https://test.invalid/catalog/342"
FIRST = {
    "event": "河站的记录员在午后调慢了钟",
    "finding": "发报员的时刻采用另一套标准",
    "event_aliases": ["a clerk reset the river clock"],
    "finding_aliases": ["the telegraph follows a second time standard"],
    "names": ["虞北", "Yú Běi"],
    "where": "河站",
    "when": "1911年5月",
    "sources": [SOURCE + "#leaf4"],
    "topics": ["地方计时"],
}
SECOND = {
    "event": "山顶站的记录员推迟了敲铃",
    "finding": "村里在等送货的人",
    "names": ["Yu Bei"],
    "when": "1912",
    "sources": [SOURCE],
}
FAR = {"event": "湖边的舞台出现灯火", "finding": "航行的人按灯的方向定位"}
FOREIGN = {
    "event": "A clerk reset the river clock!",
    "finding": "The telegraph follows a second time standard.",
    "when": "May 1911",
    "names": ["YU BEI"],
    "sources": [SOURCE + "?utm_source=test"],
}


class Ledger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="独立 安装 ")
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        build(root / "tool.zip")
        with zipfile.ZipFile(root / "tool.zip") as z:
            z.extractall(root)
        cls.tool = root / NAME / "scripts" / "topics.py"

    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="两间 工作室 ")
        self.addCleanup(t.cleanup)
        # The register requires direct paths, including on runners where
        # TMPDIR spans a symlink or a Windows short-name alias.
        self.base = Path(t.name).resolve()
        self.db = self.base / "a.sqlite3"

    def cli(self, action, *opts, card=None, code=0, db=None, scope="story"):
        cmd = [
            sys.executable,
            "-I",
            "-S",
            "-B",
            str(self.tool),
            action,
            "--db",
            str(db or self.db),
            "--scope",
            scope,
            *map(str, opts),
        ]
        if card is not None:
            cmd.extend(["--input", "-"])
        r = subprocess.run(
            cmd,
            cwd=self.base,
            capture_output=True,
            timeout=24,
            input=json.dumps(card, ensure_ascii=False).encode(),
        )
        self.assertFalse(r.stderr, r.stderr)
        data = json.loads(r.stdout.decode())
        self.assertEqual(r.returncode, code, data)
        return data

    def init(self):
        self.cli("init", "--consent")

    def hold(self, card=FIRST, job="task-1111", opts=(), code=0):
        return self.cli("reserve", "--job", job, *opts, card=card, code=code)

    def finish(self, held, cmd="deliver", stage="voice", code=0):
        opts = ["--stage", stage] if cmd == "deliver" else []
        return self.cli(cmd, "--id", held["id"], "--ticket", held["ticket"], *opts, code=code)

    def test_first_run_and_isolation(self):
        self.assertFalse(self.cli("status")["present"])
        self.cli("check", card=FIRST, code=2)
        self.cli("init", code=2)
        self.assertFalse(self.db.exists())
        self.init()
        self.cli("init", "--consent", code=1)
        self.cli("check", card=FIRST, scope="other", code=1)
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "clear")
        self.assertEqual(self.cli("list")["events"], [])
        h = self.hold()
        self.finish(h)
        self.assertNotIn("河站", str(self.cli("check", card=FIRST)))
        self.assertNotIn("matches", self.cli("check", "--advisory", card=FIRST))
        self.assertNotIn(h["ticket"], str(self.cli("list")))
        self.cli("disable")
        self.cli("list", code=1)
        self.cli("check", card=FIRST, code=1)
        self.cli("reserve", "--job", "abcde12345", card=FIRST, code=1)
        self.cli("enable", "--consent")
        self.assertEqual(len(self.cli("list")["events"]), 1)
        self.cli("clear", "--confirm", "wrong", code=1)
        self.cli("clear", "--confirm", "story")
        self.assertFalse(self.cli("status")["enabled"])
        self.cli("enable", "--consent")
        self.assertEqual(self.cli("list")["events"], [])

    def test_translations_and_same_source(self):
        self.init()
        h = self.hold()
        self.finish(h)
        self.assertEqual(self.cli("check", card=FOREIGN)["decision"], "same")
        self.assertEqual(self.cli("check", card=dict(FOREIGN, when="1914"))["decision"], "review")
        self.hold(FOREIGN, "foreign-one", code=1)
        self.assertEqual(self.cli("check", card=dict(FAR, topics=["地方计时"]))["decision"], "related")
        self.assertEqual(self.cli("check", card=FAR)["matches"], [])
        self.assertEqual(self.cli("check", card=SECOND)["decision"], "review")
        self.hold(SECOND, "foreign-two", code=1)
        token = self.cli("check", card=SECOND)["matches"][0]["review_token"]
        other = self.hold(SECOND, "foreign-two", ("--distinct", token))
        self.finish(other)
        self.assertEqual(len(self.cli("list")["events"]), 2)

    def test_migration_and_stale_preview(self):
        self.init()
        row = {"date": "2024-02-29", "card": FIRST, "stage": "voice"}
        records = dict(format="true-story-events/1", events=[row, row, dict(row, card=SECOND)])
        a = self.cli("preview", card=records)
        self.assertEqual(a["existing"], [2])
        self.assertEqual(len(a["review"]), 1)
        self.assertFalse(self.cli("list")["events"])
        self.cli("import", "--confirm", a["preview"], card=dict(records, events=[row]), code=1)
        self.cli("import", "--confirm", a["preview"], card=records)
        self.cli("import", "--confirm", a["preview"], card=records, code=1)
        self.assertFalse(self.cli("preview", card=records)["add"])
        self.assertEqual(len(self.cli("list")["events"]), 1)
        self.cli("preview", card=dict(records, enabled=True), code=1)
        file = self.base / "copy.json"
        self.cli("export", "--output", file)
        self.cli("export", "--output", file, code=1)
        data = json.loads(file.read_text(encoding="utf8"))
        self.assertEqual(set(data), {"events", "format"})
        self.assertNotIn("job", str(data))
        db = self.base / "migrated.sqlite3"
        self.cli("init", "--consent", db=db)
        token = self.cli("preview", card=data, db=db)["preview"]
        self.cli("import", "--confirm", token, card=data, db=db)
        self.assertEqual(self.cli("check", card=FIRST, db=db)["decision"], "same")
        self.cli("clear", "--confirm", "story")
        self.assertEqual(self.cli("check", card=FIRST, db=db)["decision"], "same")

    def test_stale_owner_and_durable_receipt(self):
        self.init()
        h = self.hold()
        h2 = self.hold()
        self.assertEqual(h2["ticket"], h["ticket"])
        self.finish(h, "renew")
        # Commit the simulated expiry and release the Windows file handle before cleanup.
        with closing(sqlite3.connect(self.db)) as c:
            c.execute("UPDATE leases SET expiry=0")
            c.commit()
        f = self.hold(FOREIGN, "other-task")
        for mode in ("renew", "deliver", "release"):
            self.finish(h, mode, code=1)
        self.finish(f)
        self.assertEqual(self.finish(f)["decision"], "already_delivered")
        self.assertEqual(self.hold(FOREIGN, "other-task")["decision"], "already_delivered")
        self.assertEqual(len(self.cli("list")["events"]), 1)

    def test_concurrent_processes(self):
        self.init()
        for cards in ((FIRST, FIRST), (FOREIGN, FIRST), (FIRST, FOREIGN)):

            def race(i, cards=cards):
                r = subprocess.run(
                    [
                        sys.executable,
                        "-I",
                        "-S",
                        "-B",
                        str(self.tool),
                        "reserve",
                        "--scope",
                        "story",
                        "--db",
                        str(self.db),
                        "--input",
                        "-",
                        "--job",
                        "window-0" + str(i),
                    ],
                    cwd=self.base,
                    input=json.dumps(cards[i]).encode(),
                    capture_output=True,
                    timeout=24,
                )
                return r.returncode, json.loads(r.stdout)

            with cf.ThreadPoolExecutor(2) as ex:
                result = list(ex.map(race, range(2)))
            self.assertEqual(sorted(r[0] for r in result), [0, 1], result)
            self.assertEqual(self.cli("list")["active"], 1)
            self.finish(next(r[1] for r in result if not r[0]), "release")
            self.assertEqual(self.cli("list")["active"], 0)

    def test_feedback_continuation_and_release(self):
        self.init()
        h = self.hold()
        self.finish(h, stage="pitch")
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "recent")
        k = h["id"]
        n = self.hold(FIRST, "continue-01", ("--id", k))
        self.finish(n, stage="script")
        n = self.hold(FIRST, "continue-02", ("--id", k))
        self.finish(n, stage="film")
        details = self.cli("show", "--id", k)
        self.assertEqual(len(details["versions"]), 3)
        self.cli(
            "revise",
            "--id",
            k,
            "--confirm",
            details["revision"],
            "--stage",
            "correction",
            "--correct-stage",
            card=FIRST,
        )
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "verify_claim")
        self.cli("forget", "--id", k, "--confirm", details["revision"], code=1)
        self.cli("forget", "--id", k, "--confirm", self.cli("show", "--id", k)["revision"])
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "clear")

    def test_unavailable_and_nonportable(self):
        self.init()
        for invalid in (
            {"unknown": "old"},
            dict(FIRST, sources=["file:///a"]),
            dict(FIRST, names=["a\nb"]),
            dict(FIRST, names=["C:\\users\\test"]),
            dict(FIRST, enabled=True),
            dict(FIRST, sources=["https://abc:password@example.com/"]),
            dict(FIRST, sources=["https://test.invalid/?token=secret"]),
        ):
            self.cli("check", card=invalid, code=1)
        f = self.base / "unrelated.sqlite3"
        f.write_bytes(b"keep")
        self.cli("check", card=FIRST, db=f, code=2)
        self.assertEqual(f.read_bytes(), b"keep")
        self.cli("init", "--consent", db=self.tool.parent / "internal.sqlite3", code=1)
        h = self.hold()
        self.db.chmod(0o400)
        try:
            self.finish(h, code=2)
        finally:
            self.db.chmod(0o600)
        self.finish(h)
        self.assertEqual(len(self.cli("list")["events"]), 1)

    def test_missing_anchor_and_owner_recovery(self):
        self.init()
        t = self.cli("check", card={"title": "An enticing title"})
        self.assertTrue(t["review_required"])
        self.assertEqual(t["decision"], "insufficient")
        r = self.hold()
        self.finish(r)
        self.hold(SECOND, "not-a-continuation", ("--id", r["id"]), code=1)
        other = self.hold(FAR, "independent-002")
        self.cli("disable")
        self.cli("enable", "--consent")
        self.finish(other, code=1)
        self.assertEqual(len(self.cli("list")["events"]), 1)
        self.assertTrue(self.cli("check", card=FAR)["warnings"])

    def test_only_selected_catalogue_and_replay(self):
        path = self.base / "records.jsonl"
        rows = [dict(id=str(i), text="Unique row " + str(i), location="p." + str(i)) for i in range(20)]
        rows.append(dict(id="20", text="UNIQUE row 0", location="p.20"))
        path.write_bytes(("\n".join(map(json.dumps, rows)) + "\n").encode())

        def draw(file, seed, code=0):
            out = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-S",
                    "-B",
                    str(self.tool.with_name("draw_leads.py")),
                    str(file),
                    "--seed",
                    str(seed),
                    "--count",
                    "3",
                ],
                capture_output=True,
                cwd=self.base,
            )
            self.assertEqual(out.returncode, code, out.stdout)
            self.assertFalse(out.stderr)
            return json.loads(out.stdout)

        first = draw(path, 123)
        self.assertEqual(first, draw(path, 123))
        self.assertNotEqual(first["leads"], draw(path, 444)["leads"])
        self.assertEqual(first["unique_descriptions"], 20)
        self.assertTrue(first["review_required"])
        self.assertEqual(len({x["record"] for x in first["leads"]}), 3)
        self.assertFalse(self.db.exists())
        csv = self.base / "records.csv"
        csv.write_bytes("id,text,location\n2,只是一条线索,第六页\n".encode("utf-8-sig"))
        self.assertEqual(draw(csv, 2)["leads"][0]["source_data"]["text"], "只是一条线索")
        for text in [
            "text,text,url\na,b,https://example.org",
            "text,url\na,file:///secret",
            "text,location,private\na,b,c",
        ]:
            csv.write_bytes(text.encode())
            draw(csv, 3, code=1)

    def test_recheck_after_import_and_account_collisions(self):
        self.init()
        row = {"date": "2020-08-04", "stage": "pitch", "card": FIRST}
        inp = {"format": "true-story-events/1", "events": [row]}
        pre = self.cli("preview", card=inp)
        claim = self.hold()
        self.cli("import", "--confirm", pre["preview"], card=inp, code=1)
        interim = self.cli("preview", card=inp)
        self.assertEqual(interim["add"], [])
        self.finish(claim, "release")
        ok = self.cli("preview", card=inp)
        self.cli("import", "--confirm", ok["preview"], card=inp)
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "revisit")
        self.cli("export", "--output", self.base / "slice.json", "--slice", "1")
        self.cli("export", "--output", self.base / "negative.json", "--slice", "0", code=1)
        self.assertFalse((self.base / "negative.json").exists())

    def test_linearizable_same_alias_and_opposite_order(self):
        # One factual event can arrive through a different route first. Hold both forms for the full transaction.
        self.init()
        h = self.hold(FOREIGN)
        self.assertEqual(self.cli("check", card=FIRST)["decision"], "same")
        self.hold(FIRST, "another-2", code=1)
        self.finish(h, "release")
        self.assertFalse(self.cli("list")["events"])

    def test_stale_distinct_and_owner_stage_guard(self):
        self.init()
        h = self.hold()
        self.finish(h, stage="film")
        former = self.cli("check", card=SECOND)["matches"][0]["review_token"]
        rev = self.cli("show", "--id", h["id"])["revision"]
        changed = dict(FIRST, finding="重新核对了新发现")
        self.cli("revise", "--id", h["id"], "--confirm", rev, "--stage", "pitch", card=changed, code=1)
        self.cli("revise", "--id", h["id"], "--confirm", rev, "--stage", "film", card=changed)
        self.hold(SECOND, "later-job", ("--distinct", former), code=1)
        self.assertEqual(self.cli("check", card=changed)["decision"], "same")
        current = self.cli("check", card=SECOND)["matches"][0]["review_token"]
        self.assertNotEqual(current, former)
        now = self.hold(SECOND, "later-job", ("--distinct", current))
        self.finish(now, stage="voice")
        file = self.base / "both.json"
        self.cli("export", "--output", file)
        db = self.base / "other.sqlite3"
        self.cli("init", "--consent", db=db)
        args = ("--input", file, "--separate", "2")
        first = self.cli("preview", "--input", file, db=db)
        self.assertEqual(len(first["review"]), 1)
        again = self.cli("preview", *args, db=db)
        self.cli("import", *args, "--confirm", first["preview"], db=db, code=1)
        self.assertEqual(self.cli("import", *args, "--confirm", again["preview"], db=db)["added"], 2)
        self.assertFalse(self.cli("preview", "--input", file, db=db)["add"])
        self.assertEqual(len(self.cli("list", db=db)["events"]), 2)

    def test_source_slug_and_measurement(self):
        self.init()
        card = dict(
            FIRST,
            finding="Mass 10.5 kg",
            finding_aliases=[],
            sources=["https://example.org/task-management-process"],
        )
        self.finish(self.hold(card))
        self.assertEqual(self.cli("check", card=dict(card, finding="Mass 105 kg"))["decision"], "review")
        self.assertEqual(self.cli("check", card=dict(card, finding="Mass １０．５ kg"))["decision"], "same")
        self.cli("check", card=dict(card, sources=["https://example.org/sk-secret_access_token"]), code=1)

    def test_free_translation_is_reviewed_without_a_matching_proper_name(self):
        self.init()
        original = dict(event="渡口工匠不肯换掉旧船桨", finding="工匠用刻痕记下水位")
        self.finish(self.hold(original), stage="script")
        candidate = dict(
            event="A ferryman kept a paddle",
            finding="Its notches tracked the water",
            names=["Ji", "吉"],
        )
        self.assertEqual(self.cli("check", card=candidate)["decision"], "translation_check")
        candidate.update(event_aliases=["渡口工匠留下船桨"], finding_aliases=["刻痕记录水位"])
        report = self.cli("check", card=candidate)
        self.assertEqual(report["decision"], "review")
        self.assertIn("wording", report["matches"][0]["reasons"])
        self.hold(candidate, "other-window", code=1)

    def test_language_coverage_with_shared_alphabet(self):
        self.init()
        en = dict(event="She sent a folded map", finding="A spring marked the border", languages=["en"])
        fr = dict(event="Elle posta une carte pliee", finding="La source indiquait la limite", languages=["fr"])
        self.finish(self.hold(en), stage="film")
        self.assertEqual(self.cli("check", card=fr)["decision"], "translation_check")
        self.hold(fr, "unverified", code=1)
        self.cli("check", card=dict(fr, languages=["fr", "en"]), code=1)
        self.cli("check", card=dict(fr, languages=[{}]), code=1)
        bridged = dict(fr, languages=["fr", "en"], event_aliases=[en["event"]], finding_aliases=[en["finding"]])
        self.assertEqual(self.cli("check", card=bridged)["decision"], "same")
        self.hold(bridged, "linked-id", code=1)
        new = dict(fr, languages=["fr", "en"], event_aliases=["A raft"], finding_aliases=["The wind"])
        self.assertEqual(self.cli("check", card=new)["decision"], "clear")

    def test_disjoint_scripts_warn_then_recheck(self):
        self.init()
        first = dict(event="南岸裁缝在袖口缝了一根线", finding="深浅标记接班次数", names=["钟秋"])
        self.finish(self.hold(first), stage="film")
        alt = dict(
            event="On the river bank a stitch marked a shift",
            finding="The thread colour counted handovers",
            names=["Zhong Qiu"],
        )
        report = self.cli("check", card=alt)
        self.assertEqual(report["decision"], "translation_check")
        self.assertNotIn("钟秋", str(report))
        self.assertTrue(report["review_required"])
        self.hold(alt, "new-attempt", code=1)
        self.assertEqual(self.cli("check", card=dict(alt, names=["Zhong Qiu", "钟秋"]))["decision"], "review")
        linked = dict(alt, event_aliases=[first["event"]], finding_aliases=[first["finding"]])
        self.assertEqual(self.cli("check", card=linked)["decision"], "same")
        brief = dict(event="A different event", finding="A different outcome")
        self.hold(brief, "new-attempt", ("--accept-partial", report["coverage_token"]), code=1)
        coverage = self.cli("check", card=brief)["coverage_token"]
        partial = self.hold(brief, "new-attempt", ("--accept-partial", coverage))
        self.assertTrue(partial["warnings"])
        self.finish(partial, "release")
        batch = {
            "format": "true-story-events/1",
            "events": [dict(card=alt, stage="script", date="2001-01-01")],
        }
        self.assertEqual(self.cli("preview", card=batch)["review"][0]["reason"], "review")
