"""Build the Chinese assembly bench sheets from the frozen PROTO1 population."""
from pathlib import Path
import argparse
import hashlib
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "population.json").read_text(encoding="utf-8-sig"))
OUT = ROOT / "output" / "pdf"
DATE = DATA["variant_date"]
GRAY = colors.Color(0.94, 0.94, 0.94)


def verify_sources():
    for name, expected in DATA["source_hashes"].items():
        raw = (ROOT.parent / name).read_bytes().replace(b"\r\n", b"\n")
        actual = hashlib.sha256(raw).hexdigest()
        if actual != expected:
            raise ValueError(f"Source changed: {name}; review the population before rebuilding")
    refs = [r for g in DATA["groups"] for r in g["refs"]]
    assert len(refs) == len(set(refs)) == 157
    fitted = [r for g in DATA["groups"] if g["status"] == "FIT" for r in g["refs"]]
    assert len(fitted) == 127
    assert len([g for g in DATA["groups"] if g["status"] == "FIT"]) == 40
    return fitted


def style(size=10, bold=False, leading=None):
    return ParagraphStyle("body", fontName="CNBold" if bold else "CN", fontSize=size,
                          leading=leading or size * 1.42, wordWrap="CJK", alignment=TA_LEFT,
                          textColor=colors.black, spaceAfter=0)


def para(text, size=10, bold=False):
    return Paragraph(escape(text).replace("\n", "<br/>"), style(size, bold))


def draw_p(c, text, x, top, width, size=10, bold=False):
    p = para(text, size, bold)
    _, height = p.wrap(width, 1000)
    p.drawOn(c, x, top - height)
    return top - height


def checkbox(c, x, y, label, size=8.5):
    c.setLineWidth(0.55)
    c.rect(x, y - 1, 7, 7)
    c.setFont("CN", size)
    c.drawString(x + 11, y - 1, label)


def header(c, title, subtitle, width, height, page, total):
    c.setFillColor(colors.black)
    c.setFont("CNBold", 17)
    c.drawString(28, height - 36, title)
    c.setFont("CN", 8.5)
    c.drawString(28, height - 53, subtitle)
    c.setLineWidth(0.7)
    c.line(28, height - 62, width - 28, height - 62)
    c.setFont("CN", 8)
    c.drawString(28, 22, f"Robot V1 / v0.3-PROTO1 / {DATE} / 每车一路摄像头、暂不装 U10")
    c.drawRightString(width - 28, 22, f"{page} / {total}")


def labels(g):
    r = g["refs"][0]
    if r.startswith("R"):
        v = g["spec"].removeprefix("Resistor ").replace("kohm", "kΩ").replace("ohm", "Ω")
        return f"电阻 {v}", "0805 / 1% / 至少 0.125 W", "无极性；先核对阻值，再剪料带。"
    caps = {
        "C9": ("陶瓷电容 10 nF", "0.01 μF / 0805 / X7R / ≥25 V"),
        "C5": ("陶瓷电容 22 nF", "0.022 μF / 0805 / X7R / ≥25 V"),
        "C2": ("陶瓷电容 100 nF", "0.1 μF / 0805 / X7R / ≥25 V"),
        "C3": ("陶瓷电容 1 μF", "0805 / X7R / ≥25 V"),
        "C4": ("陶瓷电容 4.7 μF", "0805 / X7R / ≥25 V"),
        "C34": ("陶瓷电容 10 μF", "0805 / X7R / 25 V / 10%"),
        "C29": ("陶瓷电容 47 μF", "0805 / X5R / 10 V / 20%"),
        "C1": ("电解电容 470 μF", "≥16 V / 直径 8 mm / 脚距 3.5 mm"),
    }
    if r in caps:
        note = "无极性；小电容通常无字，保留料袋标签。"
        if r == "C34": note = "只装摄像头 A 的 C34；C40 不装。"
        if r == "C29": note = "GRM21BR61A476ME15K；原 10 μF 的试装替代，须带载验证。"
        if r == "C1": note = "有极性：外壳负极条纹对 GND；免费件先核对尺寸、ESR/纹波额定。"
        return *caps[r], note
    mapping = {
        "D1": ("SSC54-E3/57T", "SMC / DO-214AB", "条纹端 = 阴极 K = 焊盘 1；焊盘 2 为阳极。"),
        "D2": ("BAT54S,215", "SOT-23 / 串联双二极管", "必须是 BAT54S；1=GND，2=3.3V MCU，3=电流采样。"),
        "Q1": ("2N7002MTF", "SOT-23 / N 沟道 MOS 管", "1=栅极 G，2=源极 S，3=漏极 D；核对朝向。"),
        "U1": ("AP2112K-3.3TRG1", "SOT-23-5 / 3.3 V 稳压器", "给外围产生 3.3 V；先定位 1 脚。"),
        "U2": ("DRV8874PWPR", "HTSSOP-16 / 带底部散热焊盘", "电机驱动裸芯片；底部焊盘必须焊好。"),
        "U4": ("SN74LVC1G74DCUR", "VSSOP-8 / 脚距 0.5 mm", "锁存逻辑；1 脚对 PCB 1 脚，勿按文字朝向判断。"),
        "U5": ("SN74LVC125APWR", "TSSOP-14 / 脚距 0.65 mm", "编码器接口缓冲；显微镜检查引脚锡桥。"),
        "U9": ("ESP32-S3-WROOM-1-N16", "ESP32-S3 模组 / 不是开发板", "底部接地焊盘要焊；天线区域留空，不加金属遮挡。"),
        "U11": ("SN74LVC1G11DCKR", "SC70-6 / SOT-363", "逻辑门；勿与相似外形的 U13 混料。"),
        "U12": ("TLV803EA30DBZR", "SOT-23 / 电压监控器", "U12、U17 都保留；不是本次省略的看门狗。"),
        "U13": ("TPD2E2U06DCKR-TP", "TECHPUBLIC / SC70-3 / SOT-323", "替代料；1=USB D-，2=USB D+，3=GND；核对实物资料。"),
        "U14": ("TMUX1511PWR", "TSSOP-14 / 脚距 0.65 mm", "U14/U15/U16 电源域隔离均保留；C35 也要焊。"),
        "U18": ("SN74LVC1G08DBVR", "SOT-23-5", "逻辑门；封装相似不表示能与 U1 互换。"),
        "J21": ("USB4105-GF-A-060", "USB-C / 16 针 / 顶面安装", "先对齐细引脚与外壳脚；USB 不给主板供电。"),
        "J1": ("2P 接线端子", "5.08 mm / Phoenix 1715721", "插线口向板外；先试装，再焊透孔脚。"),
        "J3": ("4P 接线端子", "5.08 mm / Phoenix 1715747", "每位可用两只匹配的 2P；即本格每板需 6 只 2P，先试装。"),
        "J11": ("直排针 1 × 2", "间距 2.54 mm", "另备跳帽：J11 闭合运行回路；JP1 上电检查后再戴。"),
        "J8": ("直排针 1 × 4", "间距 2.54 mm", "剪到 4 针；不要带电插拔外设。"),
        "J20": ("直排针 1 × 5", "间距 2.54 mm", "J22 摄像头只接 1=5V、2=GND；本方案其余脚不接。"),
        "J14": ("直排针 1 × 6", "间距 2.54 mm", "两路 UWB；6 脚不接，不能把 5 V 接到模块。"),
        "J17": ("直排针 1 × 7", "间距 2.54 mm", "两路 ToF；不同载板要按信号接线，不能盲插。"),
        "SW1": ("PTS645SL43SMTR92LFS", "贴片轻触开关 / 按杆高 4.3 mm", "免费替代件先核对脚位、尺寸和按下导通关系。"),
    }
    return mapping[r]


def build_mats():
    width, height = 792, 612
    path = OUT / "Robot_V1_PROTO1_Component_Placement_Mats_CN.pdf"
    c = canvas.Canvas(str(path), pagesize=(width, height))
    c.setTitle("Robot V1 PROTO1 中文元件分料摆放纸")
    c.setAuthor("ECE445 project")
    items = []
    for g in DATA["groups"]:
        if g["status"] != "FIT": continue
        title, pkg, note = labels(g)
        items.append((title, pkg, "焊到：" + "、".join(g["refs"]),
                      f"每板 {g['qty']} 个位置 / 三板 {g['qty'] * 3} 个位置", note))
    items.extend([
        ("板外电解电容 100 μF", "≥16 V / 有极性 / UWB 就近去耦", "焊到：每个 UWB 模块的 3.3V 与 GND 之间",
         "每车 2 只 / 三车 6 只 / 无主板位号", "正极接 3.3V，负极接 GND；引线短，外露脚绝缘。"),
        ("板外陶瓷电容 100 nF", "0.1 μF / ≥10 V / 就近去耦", "焊到：每个 UWB 模块的 3.3V 与 GND 之间",
         "每车 2 只 / 三车 6 只 / 无主板位号", "与 100 μF 并联，优先用免费件；不计入主板 C 位号数量。"),
    ])
    assert len(items) == 42
    boxw, boxh, gap = 238, 235, 11
    for page in range(7):
        header(c, f"元件分料摆放纸  {page + 1}/7", "Letter 横向、单面、实际大小打印；A4 请选适合页面。一次只装一块板，另两块数量作备料参考。", width, height, page + 1, 7)
        for j, (title, pkg, refs, qty, note) in enumerate(items[page * 6:page * 6 + 6]):
            x = 28 + (j % 3) * (boxw + gap)
            top = 538 - (j // 3) * (boxh + gap)
            bottom = top - boxh
            c.setLineWidth(0.8)
            c.rect(x, bottom, boxw, boxh)
            y = draw_p(c, title, x + 9, top - 9, boxw - 18, 12.3, True) - 4
            y = draw_p(c, pkg, x + 9, y, boxw - 18, 8.4) - 6
            y = draw_p(c, refs, x + 9, y, boxw - 18, 10.1, True) - 5
            y = draw_p(c, qty, x + 9, y, boxw - 18, 8.7) - 4
            y = draw_p(c, note, x + 9, y, boxw - 18, 8.4)
            area_top = y - 10
            assert area_top >= bottom + 80, (title, y, area_top)
            c.setLineWidth(0.45)
            c.setDash(2, 3)
            c.rect(x + 9, bottom + 25, boxw - 18, area_top - bottom - 25)
            c.setDash()
            c.setFillColor(colors.Color(0.48, 0.48, 0.48))
            c.setFont("CN", 8)
            c.drawCentredString(x + boxw / 2, (bottom + 25 + area_top) / 2 - 3, "摆放区：保留料带 / 带标签的小袋")
            c.setFillColor(colors.black)
            for k in range(3): checkbox(c, x + 10 + k * 77, bottom + 11, f"车 {k + 1} 已焊", 8)
        c.setFont("CN", 7.5)
        c.drawString(28, 42, "不是 PCB 实物比例图。R=电阻，C=电容，J=接口；位号从板顶面读取。IC 留在料带或防静电袋内，普通纸不作防静电垫。")
        c.showPage()
    c.save()
    return path


class Manual:
    def __init__(self):
        self.path = OUT / "Robot_V1_PROTO1_Soldering_and_Checks_CN.pdf"
        self.c = canvas.Canvas(str(self.path), pagesize=(612, 792))
        self.c.setTitle("Robot V1 PROTO1 中文焊接与检查说明")
        self.c.setAuthor("ECE445 project")
        self.page = 0

    def start(self, title):
        if self.page: self.end()
        self.page += 1
        header(self.c, title, "制造版：Robot_V1/v0.3；适用三辆车。本文是装配变体说明，不更改已经制造的 PCB。", 612, 792, self.page, 6)
        self.y = 716

    def text(self, text, size=10):
        if size >= 9: size += 1
        self.y = draw_p(self.c, text, 30, self.y, 552, size) - 8

    def section(self, title):
        self.y -= 2
        self.y = draw_p(self.c, title, 30, self.y, 552, 13, True) - 6

    def table(self, rows, widths, size=9, row_heights=None):
        size += 1
        cells = [[para(str(cell), size, i == 0) for cell in row] for i, row in enumerate(rows)]
        t = Table(cells, colWidths=widths, rowHeights=row_heights, hAlign="LEFT")
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), GRAY),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        _, h = t.wrap(552, 1000)
        t.drawOn(self.c, 30, self.y - h)
        self.y -= h + 10

    def checks(self, entries, size=10):
        size += 1
        for text in entries:
            checkbox(self.c, 31, self.y - 9, "", size)
            self.y = draw_p(self.c, text, 46, self.y, 536, size) - 7

    def end(self):
        assert self.y >= 40, f"Page {self.page} overflow: {self.y}"
        self.c.showPage()

    def save(self):
        self.end()
        assert self.page == 6
        self.c.save()
        return self.path


def build_manual():
    m = Manual()
    m.start("01  先确定这次焊什么")
    m.text("按已制造的 v0.3-PROTO1 装配：每车 1 个 Wi-Fi 摄像头、2 个 UWB、2 个 ToF、2 个 6V 电机。本次暂不实现 U10 独立硬件看门狗；不装第二路摄像头，也不增加外接急停按钮。先完成并验证第一块板，再复制到另外两块。")
    m.section("分料纸怎么用")
    m.text("7 张横向分料纸共 42 格：40 类主板元件，加 2 类 UWB 板外电容。把带标签的料袋或料带放进虚线框，按“焊到”位号逐个装；每完成一辆车勾一次。R 是电阻、C 是电容、U 是芯片、J 是接口，不能把电阻焊进 J 位。每板装 127 个主板位置，三板共 381 个；这不是订单件数，也不含跳帽和板外器件。")
    m.section("这次不焊的完整清单")
    m.table([
        ["位号", "不装原因 / 保留条件"],
        ["R11、R12、R13、R14", "原版默认不装：可选编码器上拉。只有实测/型号资料确认需要时才补。"],
        ["R44、R45", "原版默认不装：摄像头 UART 支路。本次摄像头通过 Wi-Fi 传图。"],
        ["U10；R38、R40；C31", "暂缓独立看门狗。R38/R40/C31 可不装；若已经装了这些无源件可以保留。R39 必须保留，给 WDO_N 上拉。"],
        ["J23、JP2、C40", "第二路摄像头 B 不使用。摄像头 A 的 J22、JP1、C34 要装。"],
        ["JP3", "摄像头 UART 选择接口不用，留空且不短接；J22 的 3/4/5 脚不接。"],
        ["TP1-TP12；H1-H4", "TP 已是裸露铜焊盘，不买测试环；H 是安装孔，不焊元件。"],
    ], [162, 390], 9.2)
    m.section("不要误删这些")
    m.text("U12/U17 电压监控、U14/U15/U16 隔离开关、C35 和 R39 都保留。关闭看门狗功能不等于删除整条使能/隔离电路。2 块 Pololu 成品驱动板属于板外备用，不焊到 U2/U3；三块主板共需要 6 颗 DRV8874 裸芯片。", 9.5)
    m.text("现有默认钢网只排除了原版的 R11-R14、R44/R45。请逐项核对本表新增不装位置的开口，遮蔽或不点锡；尤其 U10、R38/R40、C31/C40。回流后检查空位无锡桥。新版 PDF 是本次变体的操作依据；旧 Excel 供逐项查找。", 9.5)

    m.start("02  焊接顺序与方向")
    m.section("推荐顺序")
    m.text("① 核对板上版本、料袋型号和封装；先把不装位圈出，干装端子、USB 座和大电容。② 先装低矮贴片件，检查阻容值；再装细脚芯片、驱动器和 ESP 模组。③ 回流并检查后，再焊高件、透孔端子、排针和电解电容。④ 清理焊剂、充分干燥，完成断电检查后才上电。全程从板顶面读位号；本板元件在顶面，透孔脚在底面焊。")
    m.text("U2/U3/U9 有底部焊盘，须用合适的锡膏与回流/热风工艺完成底焊；只焊四周不能证明底焊合格。按锡膏和器件资料设置温度曲线，不在本文固定一个通用温度。先确认 U9 天线方向；USB 细脚、VSSOP/SC70 用显微镜检查。")
    m.table([
        ["器件 / 位置", "方向与检查重点"],
        ["C1、C8、C13", "470 μF 电解：外壳负极条纹接 GND，正极接对应电源；按板网名和极性标识复核，不只看剪短后的脚长。"],
        ["D1", "SSC54 条纹端为阴极 K，对焊盘 1 / BAT_PROTECTED；阳极对焊盘 2 / BAT_FUSED。"],
        ["D2、D3", "BAT54S 串联双二极管：1=GND，2=+3V3_MCU，3=电流采样；不能换成 BAT54/A/C。"],
        ["Q1-Q5", "2N7002MTF：1=G，2=S，3=D。与 SOT-23 电压监控器/二极管分开放。"],
        ["全部 U 位", "用器件 1 脚标记和 PCB 焊盘 1 对齐，不按印字方向猜；不同 SOT-23、SC70 芯片不可互换。"],
        ["J 与 JP；SW1/SW2", "方形铜焊盘为接口 1 脚。端子插线口向外，排针垂直。开关先核对实物哪两脚常通、按下后哪两组接通。"],
    ], [122, 430], 9.3)
    m.section("已选替代料与免费件：装前再看一次")
    m.text("C29 用 47 μF / 10V / 0805 的 GRM21BR61A476ME15K，原设计是 10 μF；这是试装替代，需检查有效电容、启动与负载响应，不能当作已经实测合格。C34 仍为 10 μF / 25V；不要把 C29 的替代料混到高压输入。", 9.5)
    m.text("U13 已选 TECHPUBLIC TPD2E2U06DCKR-TP：1=D-、2=D+、3=GND，须核对实物料袋/资料。免费 470 μF 要满足直径 8 mm、脚距 3.5 mm、耐压至少 16V，并核对 ESR/纹波额定；仅容量相同不能确认适用。4P 端子可由两只匹配 2P 拼装，但必须先试装孔距、外壳和插线方向。", 9.5)

    m.start("03  断电检查：先检查，再通电")
    m.checks([
        "拔掉电池、USB、下载器、转换模块输出及全部外设；电容安全放电后，确认电压已接近零再测电阻/通断。不要用金属直接短接大电容。",
        "逐格核对分料纸：无漏装、错值、偏移、立碑；第一块板尤其检查 10 kΩ / 100 kΩ、10 nF / 100 nF。按第 1 页确认所有不装位。",
        "放大检查 USB 细脚、全部 U 位和底部透孔脚：无锡桥、锡珠、翘脚、虚焊；底部焊盘有可信的回流工艺依据，不能仅凭引脚导通判定。",
        "检查电解、D1、D2/D3、Q 和芯片 1 脚方向；清理焊剂并干燥。JP1 暂不戴跳帽，JP2/JP3 保持空置。",
        "电源对 GND 测电阻，记录初始和稳定读数。电容充电会使读数变化；蜂鸣不是充分的短路判断，持续低阻或异常读数须查明后再供电。",
        "检查 J3/J4/J19 每根线和相邻脚无误短接；独立测转换模块输出再接主板。确认 USB VBUS 没被误接到主板供电轨。",
    ], 9.8)
    m.section("测点速查：电压档黑表笔接 TP6 / GND")
    m.table([
        ["测点", "含义", "预期 / 使用条件"],
        ["TP1", "BAT_SW", "总开关后的电池电压，不是固定 6V"],
        ["TP2", "VMOTOR_6V", "电机电源标称 6.0V"],
        ["TP3 / TP4 / TP7", "5V / 外围 3.3V / MCU 3.3V", "分别标称 5.0V / 3.3V / 3.3V"],
        ["TP5", "MOTOR_ENABLE", "上电未 ARM 前应为低"],
        ["TP8 / TP9", "RESET_OK / IO_READY", "MCU 电源有效 / MCU 与外围两路均有效后才高"],
        ["TP10", "VBAT_SENSE", "标称约 0.24975 × 被测电池电压；须实测校准"],
        ["TP11 / TP12", "左 / 右电流 ADC", "标称约 0.47865 V/A；须实测校准"],
    ], [111, 184, 257], 9)
    m.table([
        ["断电测阻记录", "初始读数（Ω）", "稳定读数（Ω）", "已接模块 / 备注"],
        ["6V 电机轨", "", "", ""],
        ["5V 系统轨", "", "", ""],
        ["3.3V MCU", "", "", ""],
        ["3.3V 外围", "", "", ""],
    ], [130, 108, 108, 206], 9, [28] * 5)
    m.text("先确认测量时有哪些模块仍接着，不用一个通用欧姆阈值代替排查。此页可按三块板各打印一份，板号：____________。", 9.2)

    m.start("04  分步上电与功能验证")
    m.table([
        ["顺序", "操作与通过条件"],
        ["1. 空载电源", "轮子架空，电机、UWB、ToF、摄像头均断开。用限流台式电源；同一电源轨不要同时接两个主动电源。限流值按当前负载保守设置，不能为强行启动持续加大。过流、迅速发热或电压塌陷就断电。"],
        ["2. MCU", "先供 MCU 3.3V，检查 TP7、TP8、U9 供电、BOOT/复位和静止时 TP5 为低。烧录匹配 N16 模组的程序，测试 USB 下载、枚举、反复复位。USB 本身不为主板供电。"],
        ["3. 外围电源", "加入 5V，测 TP3=标称 5V、U1 输出 TP4=标称 3.3V；只有两路有效时 TP9 才高。检查 U1 温升和负载响应，再接外围。额定偏差按电源/器件资料判定，不只看能否开机。"],
        ["4. 使能与掉线", "确认程序初始 ARM=低、RUN_REQUEST=低、PWM=0；J11 跳帽闭合后才允许使能。新 ARM 上升沿才能重新允许。实际测试主机命令超时、复位和拔掉通信，记录 MOTOR_ENABLE/nSLEEP 是否拉低；不能假定相关固件已经完成。"],
        ["5. 电机", "电机转换模块单独调到 6.0V 后再接。先一只电机低 PWM，再另一只；验证方向、编码器和电流采样。约 1.49A 是设计限流标称，须测量确认。先完成低负载，再受控测试启停/反转和双电机。"],
        ["6. 传感器/相机", "每次断电后只新增一个模块：先 UWB，再 ToF，最后摄像头。每加一次复查电压、电流和发热；测试两路 ToF 地址分配、无线同时工作及摄像头启动时电压跌落。"],
    ], [88, 464], 9.3)
    m.section("没有 U10 后，哪些能力暂时没有")
    m.text("R39 使 WDO_N 保持上拉，主板不会靠 U10 独立检测 ESP 的心跳丢失。ESP 可以在与电脑失联时主动停机，但如果 ESP 自己卡死，就不能保证这个软件动作执行。J2 总电源开关仍要保留；调试时用它断电。本文不把“主机掉线停止”视为已实现或验证。", 9.7)
    m.section("完成整车之前还要验证")
    m.text("独立电源组合（MCU、外围、电机、USB 单独/组合）及掉电时序，要检查反灌电和非供电域信号电压；会重启不等于反灌安全。用示波器看 6V 电机轨启停回生尖峰，并检查驱动器、D1、U1 及电源走线温升。装入最终外壳、真实线束后重测。原设计文档没有实物测试结果，不能把 ERC/DRC 通过当作上述试验已通过。", 9.5)

    m.start("05  外部接线与板外补件")
    m.text("以下编号均从 PCB 顶面读，方焊盘为 1 脚；从线束插头正面看可能镜像。用通断档逐根核对，不能按线色或两端外观推断。所有连接、跳帽调整均在断电时完成。", 9.5)
    m.table([
        ["位置", "连接方法"],
        ["J1 / J2", "J1：1=BAT_FUSED 正，2=GND。J2：1=BAT_PROTECTED，2=BAT_SW，接现有总开关。沿用已确定的电池供电保护。"],
        ["J3 / J4 / J19", "各接口：1→转换器 IN+；2→IN-；3←稳压 OUT+；4←OUT-。J3=6.0V，J4=5V，J19=3.3V MCU。绝不能把电池电压接到 3 脚。"],
        ["J9/J10；J12/J13", "J9 左电机、J10 右电机，1/2 为两根电机线。J12 左、J13 右编码器：1=5V，2=GND，3=A，4=B；实物线束顺序另外核对。"],
        ["J11 / JP1", "各需一只可拔跳帽，每车两只、三车六只。J11 闭合运行回路，不等于急停；JP1 给摄像头 A 供电，先查好 5V 再断电戴上。"],
        ["J22 摄像头 A", "只接 1=5V、2=GND，3/4/5 不接；C34 要焊。使用已选 ESP32-CAM 的 5V 输入。烧录器接入外部电源前断开板上供电，避免电源互顶。"],
        ["J14 / J15 UWB", "1=外围 3.3V→模块 1/2；2=GND→7/8/16；3=主板 TX→模块 RX 15；4=主板 RX←模块 TX 14；5=RESET_N→11；6 不接。此模块焊盘表仅适用于已选 UWB 模块，换型号须重核对。"],
        ["J17 / J18 ToF", "1 不接；2=外围 3.3V→VIN；3=GND；4=SCL；5=SDA；6=XSHUT；7 不接。Adafruit 5396 与 Pololu 3692 的实物针序不同，按信号做线束，不直接对号插接。"],
    ], [112, 440], 9.1)
    m.section("UWB 旁边另加电容，不占主板 C 位号")
    m.text("每个 UWB 模块近电源处并联 100 μF 电解 + 100 nF 陶瓷，跨在 3.3V 与 GND 之间；每车各 2 只，三车各 6 只。电解正极接 3.3V。引线短，外露焊点绝缘；模块天线区不放金属、线束或紧固件。不要给 UWB 供 5V。", 9.5)
    m.text("两路 ToF 上电先拉低两个 XSHUT，再一次释放一个分配不同地址；从 100 kHz I²C 开始验证。J8 扩展：1=3.3V 外围，2=GND，3=SDA，4=SCL。J20 调试需要 3.3V 逻辑；复位/BOOT 控制须按原接线表使用开漏方式。", 9.5)
    m.section("线材与免费领取：先确认现货")
    m.text("以下是 2026-10-13 自助库存表记录，不代表今天有货；这些连接件未列入最初已领取的 17 项 Excel 申请。", 9)
    m.table([
        ["项目", "领取依据与三车数量"],
        ["2P / 4P 端子", "1715721、5.08mm：1 号柜 8 号抽屉，共需 30 只 2P（含拼成 9 个 4P）。未列 1715747 成品 4P。不要拿同抽屉 3.50mm 的 1984617。"],
        ["直排针 / 跳帽", "1 号柜 5 号抽屉仅有排针类别，长直排针现货未确认；需 2.54mm 单排公针至少 156 针，另留裁切余量。900590009 是跳帽，需 6 只，不是杜邦线。"],
        ["杜邦线 / 电源线", "未查到成品杜邦线的明确库存条目，须问 Shop；此前按已有线材/可自焊处理。杜邦线用于信号连接，电池与电机走已选电源线，不用细杜邦线替代。自焊接头绝缘并固定，避免拉扯焊盘。"],
    ], [100, 452], 8.5)

    m.start("06  三块板装配与验收记录")
    m.text("本页只记录实测，不预填“通过”。先将每块 PCB 标为车 1 / 车 2 / 车 3；测量时注明是否已接模块。若换料、飞线或改固件，应注明并重测受影响项目。未完成项目填“待测”，不要留作默认通过。", 9.5)
    m.table([
        ["项目", "车 1", "车 2", "车 3"],
        ["PCB 标识 / 装配人", "", "", ""],
        ["日期 / 固件版本", "", "", ""],
        ["位号、错值、极性、空位复核", "", "", ""],
        ["锡桥、底焊、焊剂清理检查", "", "", ""],
        ["断电测阻完成（数值另记）", "", "", ""],
        ["TP1 电池轨 / TP2 6V（V）", "", "", ""],
        ["TP3 5V（空载 / 带载，V）", "", "", ""],
        ["TP4 外围 3.3V（V）", "", "", ""],
        ["TP7 MCU 3.3V（V）", "", "", ""],
        ["TP5 未 ARM 时为低", "", "", ""],
        ["TP8 / TP9 电源时序", "", "", ""],
        ["静态 / 带载输入电流（A）", "", "", ""],
        ["两电机方向 / 编码器 / 采样", "", "", ""],
        ["双 UWB / 双 ToF / 摄像头", "", "", ""],
        ["命令超时停机 / 手动重使能", "", "", ""],
        ["分域掉电 / 反灌 / 温升 / 回生", "", "", ""],
    ], [201, 117, 117, 117], 8.7, [26] + [27] * 16)
    m.text("异常、换料与补测记录：________________________________________________________\n___________________________________________________________________________\n复核人：________________  日期：________________  结论：通过 / 待整改 / 待测试", 9.2)
    m.text("依据：BOM_PROTO1.csv、Robot_V1.kicad_pcb、Connections.csv、review/Netlist.xml，以及 review 内的 Harness_Pinout.csv、Test_Points.csv、Assembly_and_Bringup.txt。制造基线为 2026-10-08，本文变体冻结于 2026-10-22。附带 population.json 保存位号分组及四份设计源文件 SHA-256；构建时自动检查基线未变。", 8.3)
    return m.save()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
    ap.add_argument("--bold-font", default="C:/Windows/Fonts/msyhbd.ttc")
    ap.add_argument("--only", choices=["all", "mats", "manual"], default="all")
    args = ap.parse_args()
    pdfmetrics.registerFont(TTFont("CN", args.font, subfontIndex=0))
    pdfmetrics.registerFont(TTFont("CNBold", args.bold_font, subfontIndex=0))
    fitted = verify_sources()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.only in ("all", "mats"): print(build_mats())
    if args.only in ("all", "manual"): print(build_manual())
    print(f"Verified {len(fitted)} fitted PCB sites; 40 PCB groups + 2 off-board groups.")


if __name__ == "__main__":
    main()
