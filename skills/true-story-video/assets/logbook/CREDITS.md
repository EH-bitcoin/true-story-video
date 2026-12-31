# The moth in the logbook · 还真找着一只

**Photograph.** U.S. Naval Historical Center NH 96566-KN, courtesy of the Naval Surface Warfare Center, Dahlgren, Virginia. [Commons record and U.S. Navy public domain notice](https://commons.wikimedia.org/wiki/File:First_Computer_Bug,_1947.jpg) · [Public Domain Mark](https://creativecommons.org/publicdomain/mark/1.0/). The [4 April 2022 reproduction](https://upload.wikimedia.org/wikipedia/commons/e/e7/First_Computer_Bug,_1947.jpg) is identified as public domain in the United States. Check local rules for your use. The package's software license does not change the status of third-party material or imply endorsement. The bundled 2889 × 2285 JPEG retains the entire photograph, recompressed with FFmpeg at quality 3 and 4:2:0. Camera movements, cropping, rules and type are editorial additions.

**What to read.** Look at the line marked 1545. To the right of the tape, the handwriting identifies relay 70, panel F. The sentence underneath reads “First actual case of bug being found.” The [Smithsonian, object 1994.0191.01](https://www.si.edu/object/log-book-computer-bug%3Anmah_334663) dates the incident to 1947 and describes Edison's use of *bug* for electrical faults in the 1870s. The handwriting shown during the Edison passage is a detail of the 1947 page. No first inventor, individual author of the note or exact moment of discovery is claimed.

**Type.** Original raster artwork typeset in [Noto Serif SC](https://github.com/notofonts/noto-cjk/tree/main/Serif), an open font under the [SIL Open Font License 1.1](https://openfontlicense.org/). No font file is included. The archive photograph and font are not covered by the code license.

## Reframe or retime

In a copy of this folder, edit scene.json and pass the folder to render_logbook.py with --assets. All five camera paths use [centre x, centre y, visible width] in the full photo's pixels. Coordinates start at the top left. The visible height follows the 720-pixel-wide window [top, height] in output pixels. Change from and to for a new move. Use 24–720 frames per shot at 24 fps. Captions, evidence, OTIO and review markers follow these cuts. The zh and en fields are supplementary subtitle cues. Review them after changing the cut or replacing the layout.

Use --titles zh or --titles en for the design and --language zh or --language en for the optional subtitle. Use --no-captions to omit the latter. The artwork in marks.png comprises two columns of five 720 × 1280 transparent panels, Chinese on the left, English on the right. Keep the order. Replace panels in a working copy for custom lettering. In the source repository, tools/make_logbook_assets.py can typeset a replacement with Pillow and a local Noto Serif SC variable font. No font or Pillow is needed to use the bundled panels.

## 中文

照片由美国海军提供，编号 NH 96566-KN，来源页标明在美国属于公有领域。原图等尺寸重新压缩，取景、排版和红线均为后加。胶带旁边写着继电器的位置，胶带下方才是那句玩笑。“头一回，还真找着一只。”是口语意译。年份与爱迪生的用词见史密森学会馆藏说明。爱迪生段落放大的是 1947 年的手迹。

复制本目录，在 scene.json 中改 from 和 to 的横坐标、纵坐标、可见宽度，单位为原图像素。左上角为原点。frames 控制时长，24 帧为一秒。zh 和 en 是补充字幕。改后运行 python scripts/render_logbook.py 新目录 --assets 副本目录 --language zh。画面标题用 --titles 单独选中英文。--no-captions 可关闭软字幕。若需另写画面标题，请替换 marks.png 中的透明版式，左列中文、右列英文，每格 720 × 1280。渲染后应检查裁切、字距、证据位置与字幕时机。