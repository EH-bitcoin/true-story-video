const chinese = document.documentElement.lang === "zh-CN";
const demo = document.querySelector(".player video");
if (chinese) {
  document.title = "True Story Video · 成品展示";
  if (demo.textTracks.length) demo.textTracks[0].mode = "showing";
}
const players = document.querySelectorAll("video");
for (const player of players) {
  if (!chinese && player !== demo) player.textTracks[0].mode = "showing";
  player.addEventListener("play", () => {
    for (const other of players) {
      if (other !== player && !other.paused) other.pause();
    }
  });
}
function keepFilmInView() {
  for (const link of document.querySelectorAll("nav a[lang]")) link.hash = location.hash;
}
keepFilmInView();
window.addEventListener("hashchange", keepFilmInView);

const copy = document.getElementById("copy");
if (navigator.clipboard && navigator.clipboard.writeText) {
  copy.hidden = false;
  copy.textContent = chinese ? "复制" : "Copy";
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById("install").textContent);
      const message = chinese ? "已复制" : "Copied";
      copy.textContent = message;
      document.getElementById("copy-status").textContent = message;
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.getElementById("install"));
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      document.getElementById("copy-status").textContent = chinese ? "命令已选中，可手动复制" : "Command selected for copying";
    }
  });
}
