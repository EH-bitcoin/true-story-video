"""Exercise the optional local reader in Chromium and try two independent inputs."""
import json
import os
from pathlib import Path
import tempfile

from make_reader import build, HERE, load


def visit(browser, out, trial, layout, fresh=False):
    width, height = layout
    page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-CN", accept_downloads=True)
    errors = []
    page.on("console", lambda item: errors.append(item.text) if item.type == "error" else None)
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("request", lambda req: errors.append(req.url) if not req.url.startswith(("file:", "blob:")) else None)
    page.context.set_offline(True)
    page.goto(out.as_uri())
    assert page.locator("#pair article").count() == 2 and not errors, errors
    assert page.locator("#reveal").is_hidden()
    assert all(marker not in page.locator("body").inner_text() for marker in ("RC.2", "RC.3", "输入一", "输入二"))
    order = page.evaluate("order")
    assert sum(order) in (2, 3)
    labels = ("输入一", "输入二") if fresh else ("RC.2", "RC.3")
    page.locator("#next").click()
    page.locator("#prev").click()
    for i in range(5):
        assert page.evaluate("current") == i
        assert page.locator("#result").is_hidden()
        if i != 4:
            assert page.locator(".directions").first.is_hidden()
            page.locator("#mode").click()
            for letter in (0, 1):
                spoken = trial[order[i] ^ letter][i]["spoken"]
                assert page.locator("article .spoken").nth(letter).text_content() == spoken
        else:
            assert page.locator("#mode").is_hidden()
        assert page.locator(".directions").first.is_visible()
        assert page.evaluate("document.documentElement.scrollWidth") <= width
        page.locator("#answers button").nth(i).click()
        page.locator("#note").fill(f"第{i}题 <注意>。")
        if i < 4:
            page.locator("#next").click()
    page.locator("#reveal").click()
    assert page.locator("#ballot").is_hidden()
    assert page.locator("#comments").is_hidden() == fresh
    page.locator("nav button").first.click()
    if not fresh:
        page.locator("#comments summary").click()
        assert page.locator(".reviews section").count() == 2
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert "第0题 <注意>" in page.locator("#myNote").text_content()
    with page.expect_download() as file:
        page.locator("#save").click()
    report = load(file.value.path())
    results = [labels[order[0]], labels[1 - order[1]], "平手", "都退", "难判断"]
    assert [row["selected"] for row in report["items"]] == results
    assert [row["note"] for row in report["items"]] == [f"第{i}题 <注意>。" for i in range(5)]
    assert "spoken" not in json.dumps(report)
    assert not errors, errors
    page.close()


def run():
    from playwright.sync_api import sync_playwright

    sample = load(HERE / "trial.json")["submissions"]
    trial = [sample[key] for key in ("RC.2", "RC.3")]
    with tempfile.TemporaryDirectory() as space, sync_playwright() as pw:
        folder = Path(space)
        browser = pw.chromium.launch(executable_path=os.environ.get("TEST_CHROME"), headless=True)
        original = folder / "原始 试读.html"
        build(original)
        for size in [(1260, 870), (390, 880), (320, 748)]:
            visit(browser, original, trial, size)
        trial[0][0]["spoken"] += "</script><script>throw Error('Unexpected execution')</script>"
        inputs = [folder / f"draft-{v}.json" for v in (1, 2)]
        for path, data in zip(inputs, trial):
            path.write_bytes(json.dumps(data).encode())
        custom = folder / "换稿.html"
        build(custom, *inputs)
        visit(browser, custom, trial, (390, 880), fresh=True)
        try:
            build(custom, *inputs)
        except FileExistsError:
            pass
        else:
            raise AssertionError("Overwrote the previous reader")
        inputs[1].write_bytes(json.dumps(trial[1][:-1]).encode())
        try:
            build(folder / "missing.html", *inputs)
        except ValueError:
            pass
        else:
            raise AssertionError("Missing data was accepted")
        assert not (folder / "missing.html").exists()
        browser.close()
    print("Blind reader passed all three layouts, new inputs, choices, locking and export.")


if __name__ == "__main__":
    run()
