const chinese = document.documentElement.lang === "zh-CN";
const video = document.querySelector("video");
if (chinese) {
  document.title = "True Story Video · 找到那只虫";
  if (video.textTracks.length) video.textTracks[0].mode = "showing";
}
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
