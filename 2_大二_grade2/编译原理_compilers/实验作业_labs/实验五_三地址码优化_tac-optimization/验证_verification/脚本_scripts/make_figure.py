# -*- coding: utf-8 -*-
"""用 Pillow 绘制报告图 2-1：五阶段一轮的固定点迭代流程。"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "报告源稿_report-source" / "figure_optimization_pipeline.png"

W, H = 1800, 530


def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_TITLE = font(42, True)
F_STAGE = font(35, True)
F_NOTE = font(23)
F_DECIDE = font(31, True)
F_SMALL = font(23)
F_OUT = font(32, True)
F_OUT2 = font(22)

INK = (34, 45, 60)
BLUE = (47, 85, 151)
BLUE_FILL = (237, 242, 250)
ORANGE = (197, 90, 17)
ORANGE_FILL = (255, 246, 232)
GREEN = (46, 125, 50)
GREEN_FILL = (235, 247, 239)
ARROW = (95, 95, 95)


def center_text(draw, cx, cy, text, fnt, fill):
    box = draw.textbbox((0, 0), text, font=fnt)
    w = box[2] - box[0]
    h = box[3] - box[1]
    draw.text((cx - w / 2 - box[0], cy - h / 2 - box[1]), text, font=fnt, fill=fill)


def rounded(draw, xy, radius, fill, outline, width=3):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def arrow_head(draw, tip, direction, size=15, fill=ARROW):
    x, y = tip
    if direction == "right":
        pts = [(x, y), (x - size, y - size * 0.62), (x - size, y + size * 0.62)]
    elif direction == "left":
        pts = [(x, y), (x + size, y - size * 0.62), (x + size, y + size * 0.62)]
    elif direction == "down":
        pts = [(x, y), (x - size * 0.62, y - size), (x + size * 0.62, y - size)]
    elif direction == "up":
        pts = [(x, y), (x - size * 0.62, y + size), (x + size * 0.62, y + size)]
    else:
        raise ValueError(direction)
    draw.polygon(pts, fill=fill)


def main():
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    # 标题
    center_text(d, W / 2, 42, "五阶段一轮 · 迭代到不动点", F_TITLE, (31, 56, 100))

    # 五个阶段框
    bw, bh, gap = 284, 132, 56
    x0 = (W - (5 * bw + 4 * gap)) // 2
    y0 = 112
    names = ["常量传播", "拷贝传播", "常量折叠", "代数化简", "死代码删除"]
    nums = ["①", "②", "③", "④", "⑤"]
    notes = ["前向表 + 重定义失效", "拷贝链压平到根", "双常量求值 / 截断",
             "仅 0 / 1 恒等式", "后向活跃变量分析"]
    centers = []
    for i in range(5):
        x = x0 + i * (bw + gap)
        centers.append(x + bw // 2)
        rounded(d, (x, y0, x + bw, y0 + bh), 22, BLUE_FILL, BLUE, 3)
        center_text(d, x + bw / 2, y0 + 43, nums[i] + " " + names[i], F_STAGE, (31, 56, 100))
        center_text(d, x + bw / 2, y0 + 94, notes[i], F_NOTE, (88, 100, 118))
        if i < 4:
            sx, ex = x + bw + 10, x + bw + gap - 10
            yy = y0 + bh // 2
            d.line([(sx, yy), (ex, yy)], fill=ARROW, width=4)
            arrow_head(d, (ex + 2, yy), "right", 14, ARROW)

    # 第 5 阶段 → 判断框（右侧进入）
    dec_x0, dec_y0, dec_x1, dec_y1 = 650, 300, 1150, 392
    dec_cy = (dec_y0 + dec_y1) // 2
    p5x = centers[4]
    d.line([(p5x, y0 + bh), (p5x, dec_cy)], fill=ARROW, width=4)
    d.line([(p5x, dec_cy), (dec_x1 + 2, dec_cy)], fill=ARROW, width=4)
    arrow_head(d, (dec_x1 + 2, dec_cy), "left", 14, ARROW)
    d.text((1285, dec_y0 - 43), "查看本轮改动计数", font=F_SMALL, fill=(105, 105, 105))

    rounded(d, (dec_x0, dec_y0, dec_x1, dec_y1), 22, ORANGE_FILL, ORANGE, 3)
    center_text(d, (dec_x0 + dec_x1) / 2, dec_cy, "本轮代码是否有改动？", F_DECIDE, (126, 62, 10))

    # 判断框 → 下一轮（左侧回到第 1 阶段上方）
    loop_x = 42
    loop_y = 88
    d.line([(dec_x0, dec_cy), (loop_x, dec_cy)], fill=ORANGE, width=4)
    d.line([(loop_x, dec_cy), (loop_x, loop_y)], fill=ORANGE, width=4)
    d.line([(loop_x, loop_y), (centers[0], loop_y)], fill=ORANGE, width=4)
    d.line([(centers[0], loop_y), (centers[0], y0 - 2)], fill=ORANGE, width=4)
    arrow_head(d, (centers[0], y0 - 2), "down", 15, ORANGE)
    d.text((60, dec_cy - 55), "是：进入下一轮", font=F_SMALL, fill=(126, 62, 10))

    # 判断框 → 输出（下侧向右）
    out_x0, out_y0, out_x1, out_y1 = 1280, 406, 1746, 500
    out_cy = (out_y0 + out_y1) // 2
    d.line([(900, dec_y1), (900, out_cy)], fill=ARROW, width=4)
    d.line([(900, out_cy), (out_x0 - 2, out_cy)], fill=ARROW, width=4)
    arrow_head(d, (out_x0 - 2, out_cy), "right", 14, ARROW)
    d.text((930, dec_y1 + 10), "否：不再变化，停止", font=F_SMALL, fill=(105, 105, 105))

    rounded(d, (out_x0, out_y0, out_x1, out_y1), 22, GREEN_FILL, GREEN, 3)
    center_text(d, (out_x0 + out_x1) / 2, out_y0 + 31, "输出优化后的三地址码", F_OUT, (26, 80, 33))
    center_text(d, (out_x0 + out_x1) / 2, out_y0 + 68, "（不输出 n；未删除指令保持原相对顺序）", F_OUT2, (58, 105, 64))

    # 左下角图例性说明
    d.text((44, 465), "同一轮中，后一阶段能看到前一阶段刚产生的修改；任一阶段有改动即进入下一轮。",
           font=F_SMALL, fill=(105, 105, 105))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    main()
