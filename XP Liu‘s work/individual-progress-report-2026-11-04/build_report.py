"""Build the individual report from confirmed contributions and retained test data."""
from pathlib import Path
import json, math, re
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
    Spacer, PageBreak, Image, Table, TableStyle, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Circle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/pdf'
OUT.mkdir(parents=True,exist_ok=True)
PDF=OUT/'XP_Liu_Individual_Progress_Report_2026-11-04.pdf'
for name,file in [('Body','times.ttf'),('BodyBold','timesbd.ttf'),('BodyItalic','timesi.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(Path('C:/Windows/Fonts')/file)))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='BodyBold',italic='BodyItalic',boldItalic='BodyBold')
W=468
styles={
 'body':ParagraphStyle('Body',fontName='Body',fontSize=11,leading=14,spaceAfter=8),
 'h1':ParagraphStyle('Chapter',fontName='BodyBold',fontSize=17,leading=21,spaceAfter=14,keepWithNext=True),
 'h2':ParagraphStyle('Section',fontName='BodyBold',fontSize=12,leading=15,spaceBefore=9,spaceAfter=6,keepWithNext=True),
 'caption':ParagraphStyle('Caption',fontName='Body',fontSize=9.5,leading=12,spaceBefore=5,spaceAfter=10),
 'cell':ParagraphStyle('Cell',fontName='Body',fontSize=9.5,leading=12),
 'cellhead':ParagraphStyle('CellHead',fontName='BodyBold',fontSize=9.5,leading=12),
 'equation':ParagraphStyle('Equation',fontName='Body',fontSize=11,leading=16,alignment=1,spaceAfter=6),
 'ref':ParagraphStyle('Reference',fontName='Body',fontSize=10,leading=13,spaceAfter=11,leftIndent=21,firstLineIndent=-21),
 'cover':ParagraphStyle('Cover',fontName='BodyBold',fontSize=23,leading=29,alignment=1,spaceAfter=24),
 'center':ParagraphStyle('Center',fontName='Body',fontSize=12,leading=17,alignment=1,spaceAfter=10),
}
story=[]; text_record=[]
def p(text,style='body'):
    text=text.replace('<sub>', '<sub size="8" rise="2.5">').replace('<super>', '<super size="8" rise="4">')
    story.append(Paragraph(text,styles[style]));text_record.append(re.sub('<[^>]*>','',text))
def h(text,level=1):p(text,'h1' if level==1 else 'h2')
def page():story.append(PageBreak())
def fig(item,caption):story.append(KeepTogether([item,Paragraph(caption,styles['caption'])]));text_record.append(caption)
def picture(path,width):
    from PIL import Image as PILImage
    with PILImage.open(path) as im: height=width*im.height/im.width
    return Image(str(path),width=width,height=height,hAlign='CENTER')
def table(title,headers,rows,widths):
    p(title,'caption')
    cells=[[Paragraph(escape(str(x)),styles['cellhead']) for x in headers]]
    cells += [[Paragraph(escape(str(x)),styles['cell']) for x in row] for row in rows]
    t=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e9edf0')),
       ('GRID',(0,0),(-1,-1),.4,colors.HexColor('#b8bec2')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),
       ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
       ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    story.append(t);story.append(Spacer(1,9))
    text_record.extend(' | '.join(map(str,row)) for row in [headers,*rows])

INK=colors.HexColor('#243e4a');LIGHT=colors.HexColor('#f0f4f5')
def label(d,x,y,text,size=9,anchor='middle'):
    d.add(String(x,y,text,fontName='Helvetica',fontSize=size,textAnchor=anchor,fillColor=colors.black))
def box(d,x,y,w,ht,lines):
    d.add(Rect(x,y,w,ht,strokeColor=INK,fillColor=LIGHT,strokeWidth=.8))
    for i,line in enumerate(lines):label(d,x+w/2,y+ht/2+(len(lines)-1)*6-i*12,line)
def arrow(d,x1,y1,x2,y2):
    d.add(Line(x1,y1,x2,y2,strokeColor=INK,strokeWidth=1))
    a=math.atan2(y2-y1,x2-x1);s=5
    d.add(Polygon([x2,y2,x2-s*math.cos(a-.5),y2-s*math.sin(a-.5),x2-s*math.cos(a+.5),y2-s*math.sin(a+.5)],fillColor=INK,strokeColor=INK))
def system_diagram():
    d=Drawing(W,165)
    box(d,0,105,132,48,['Leader A','Encoders, tags, UWB'])
    box(d,0,12,132,60,['Follower B','Camera, encoders,','UWB and front ToF'])
    box(d,178,72,135,70,['Host computer','Position estimate','Following / parking'])
    box(d,358,72,110,70,['Robot control PCB','Motor drivers','and telemetry'])
    arrow(d,132,129,178,115);arrow(d,132,49,178,91);arrow(d,313,107,358,107)
    label(d,155,144,'data',8);label(d,337,125,'commands',8)
    d.add(Line(413,72,413,27,strokeColor=INK));arrow(d,413,27,132,27)
    label(d,293,34,'motor control and feedback',8)
    label(d,234,0,'Planned connections; camera preview and simulation are still separate.',8)
    return d
def adc_diagram():
    d=Drawing(W,125)
    label(d,11,93,'BAT_SW',9,'start');label(d,11,79,'8.4 V max',8,'start')
    d.add(Line(63,86,90,86));box(d,90,75,63,22,['R22 100k']);d.add(Line(153,86,176,86));box(d,176,75,63,22,['R65 100k'])
    d.add(Line(239,86,277,86));box(d,277,72,92,28,['U14 on']);d.add(Line(369,86,450,86))
    label(d,415,102,'VBAT_SENSE',9);label(d,445,72,'to ADC',8)
    for x,name in [(251,'R23 100k'),(411,'R47 100k')]:
        d.add(Line(x,86,x,56));box(d,x-33,32,66,24,[name]);d.add(Line(x,32,x,18));d.add(Line(x-11,18,x+11,18))
    label(d,325,53,'C22 = 100 nF',9);label(d,325,40,'VBAT_RAW to GND',8)
    label(d,234,1,'All four resistors have 1% tolerance; U14 is on.',8)
    return d
def controller_diagram():
    d=Drawing(W,112)
    items=[(0,60,103,['ACQUIRE','valid initial pose']),(125,60,103,['FOLLOW','leader moving']),(250,60,103,['PARK / ALIGN','leader stopped']),(376,60,92,['COMPLETE','settled pose'])]
    for x,y,w,lines in items:box(d,x,y,w,42,lines)
    for a,b in [(103,125),(228,250),(353,376)]:arrow(d,a,81,b,81)
    box(d,90,0,141,35,['UWB-assisted recovery']);box(d,275,0,141,35,['Latched SAFE_STOP'])
    arrow(d,176,60,161,35);arrow(d,299,60,345,35)
    label(d,54,17,'vision loss',8);label(d,400,46,'stale data / guard',8)
    return d
def results_plot():
    rows=json.loads((ROOT/'simulator/experiments/keyboard-demo-20261103/results.json').read_text())['rows']
    d=Drawing(W,150);x0=42;y0=28;pw=408;ph=100
    for tick in [0,2,4,6,8,10]:
        y=y0+tick/10*ph;d.add(Line(x0,y,x0+pw,y,strokeColor=colors.HexColor('#dddddd'),strokeWidth=.4));label(d,x0-8,y-3,str(tick),8,'end')
    d.add(Line(x0,y0,x0,y0+ph,strokeColor=INK));d.add(Line(x0,y0,x0+pw,y0,strokeColor=INK))
    for n in [0,12,24,36,47]:label(d,x0+n/47*pw,14,str(n),8)
    for i,r in enumerate(rows):d.add(Circle(x0+i/47*pw,y0+r['parking_time']/10*ph,2.1,fillColor=INK,strokeColor=INK))
    y=y0+7.13/10*ph;d.add(Line(x0,y,x0+pw,y,strokeColor=colors.HexColor('#b56b35'),strokeWidth=1,strokeDashArray=[3,3]))
    label(d,43,139,'Parking time (s)',9,'start');label(d,450,139,'Mean 7.13 s',9,'end');label(d,248,1,'Simulation case number',9)
    return d

class ReportDoc(BaseDocTemplate):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw);self.chapter_pages=[]
        self.addPageTemplates(PageTemplate(id='report',frames=[Frame(72,72,W,648,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=self.decorate))
    def decorate(self,c,doc):
        if doc.page==1:return
        c.saveState();c.setFont('Body',9)
        c.drawString(72,748,'XP Liu | Individual Progress Report')
        c.drawRightString(540,748,'ECE 445 | November 4, 2026')
        c.drawCentredString(306,43,'ii' if doc.page==2 else str(doc.page-2));c.restoreState()
    def afterFlowable(self,f):
        if isinstance(f,Paragraph) and f.style.name=='Chapter' and f.getPlainText() not in ['Abstract','Contents']:
            text=f.getPlainText();key='chapter-'+str(self.page)
            self.canv.bookmarkPage(key);self.canv.addOutlineEntry(text,key,0)
            self.notify('TOCEntry',(0,text,self.page-2,key));self.chapter_pages.append((text,self.page))

# Cover
story.append(Spacer(1,95))
p('Multi-Robot Cooperative Localization<br/>and Communication Testbed','cover')
p('Individual Progress Report','center')
story.append(Spacer(1,48))
p('XP Liu<br/>NetID xpliu2','center')
p('Team 55<br/>ECE 445 Senior Design Laboratory<br/>Fall 2026','center')
story.append(Spacer(1,40))
p('Teaching Assistant: Tim Jiang<br/>November 4, 2026','center')
page()

h('Abstract')
p('I designed the printed circuit board (PCB), selected parts, and worked on the power circuit, vehicle model, network, cameras, and following software. Since Design Review, I changed the PCB to make soldering easier. I also made the vehicle smaller and moved the board and battery. The base and mounts have been printed, but the board clips and motor mounts need changes. While waiting for the PCB, I tested the following and parking code in simulation. After one change, all 264 cases in a saved test set passed. Another 48 demo cases also passed. At the progress demo, both the ESP32 camera and phone camera worked. The phone preview ran at about 30 frames per second at 720p. The PCB arrived late, and we have not soldered it yet. My next steps are to assemble one board, test its power and motors, and connect the parts for a two-vehicle demo.')
story.append(Spacer(1,18));h('Contents')
toc=TableOfContents();toc.levelStyles=[ParagraphStyle('TOC',fontName='Body',fontSize=11,leading=18,spaceBefore=7,leftIndent=0,firstLineIndent=0)]
story.append(toc)
page()

h('1 Introduction')
h('1.1 Project goal',2)
p('Our project uses small indoor robots to study how they share data, find each other, and move together. The design uses wheel encoders, ultra-wideband (UWB) radios, cameras with AprilTags, and time-of-flight (ToF) sensors. A host computer uses the data to control the robots. I am now focusing on two robots: leader A and follower B. The original goal of three robots comes later. When A stops, B should stop behind it and face the same direction. The target gap between their shells is 10 cm. In simulation, a pass requires position error of at most 5 cm and heading error of at most 5 degrees within 30 s. Both robots must then stay stopped for at least 1 s.')
h('1.2 My role',2)
p("I designed the printed circuit board (PCB), power circuit, and vehicle model. I also selected parts and worked on the following code, simulator, network, ESP32 camera, and phone camera. I made the first vehicle 3D model and later changed its size and part locations. These jobs affect each other. The board connectors determine where wires go, and the vehicle model sets the sensor positions. The motor, camera, and sensor connections must match the board wiring and software settings.")
p('Figure 1 shows how the system is meant to work. The host computer sends movement commands. The robot boards drive the motors and send back sensor data. The browser simulator currently uses simulated data. The camera page shows real video, but that video does not yet control a real vehicle.')
fig(system_diagram(),'Figure 1. Planned system connections. The full hardware system is not connected yet.')
p('At the November 4 demo, I showed working ESP32 and phone cameras. The PCB is still unsoldered. This report covers my design work, simulation results, and remaining assembly tasks.')
page()

h('2 My Design Work')
h('2.1 Main PCB',2)
p('I changed the controller to the v0.4 PROTO2 board shown in Figure 2. It is 140 by 120 mm and has four copper layers. It includes an ESP32-S3, two DRV8874 motor drivers, encoder connections, battery-voltage sensing, USB debugging, and connections for UWB, ToF, and cameras. I enlarged pads for hand soldering, made headers and test points easier to reach, and added clearer part-value labels. I also changed the power-module pads to fit the selected modules. Putting more parts on the board reduces loose wiring. I still need to check how power faults affect the controller.')
fig(picture(ROOT/'Robot_V1/v0.4/review/PCB_Top.png',410),'Figure 2. Computer-aided design (CAD) view of my v0.4 main board. The real board is still unsoldered.')
p('The new board keeps the motor-enable circuit tied to reset. I removed the separate watchdog, fault latch, and motor-current reporting circuit to simplify assembly. This means the firmware has more work to do. It must require a new START command after reset, reject old commands, handle a low battery, and stop after a fault. These functions still need to be tested on the assembled board.')
page()

h('2.2 First PCB and UWB adapter',2)
p('My first fabricated board was v0.3 PROTO1, shown in Figure 3(a). It was 100 by 100 mm with two copper layers. Its power converters were mounted on the vehicle and connected by wires. The current v0.4 board is larger, at 140 by 120 mm, and has four layers. It provides more room for power modules, soldering, and connectors. The board became larger to make assembly easier. I made the overall vehicle smaller by changing where the parts fit.')
board_panels=Table([[picture(ROOT/'Robot_V1/v0.3/review/PCB_3D_TOP_PROTO1.png',220),picture(ROOT/'Robot_V1/UWB_Carrier/review/Assembly.png',220)],[Paragraph('(a) First controller: PROTO1',styles['caption']),Paragraph('(b) MAUWBM UWB adapter',styles['caption'])]],colWidths=[234,234])
board_panels.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),10)]))
fig(board_panels,'Figure 3. My first main board and UWB adapter design. These are CAD views at different scales.')
p('I designed the 32 by 40 mm MAUWBM UWB adapter in Figure 3(b). It connects the UWB module to the main board. Its six-pin header carries 3.3 V, ground, serial transmit and receive signals (UART), and reset/wakeup. One pin is unused. The board has local capacitors, optional power and run lights, a reset button, and two mounting holes. The antenna extends past the board edge. A separate adapter also makes the module easier to replace.')
p('For this adapter, I checked the module orientation and matched the vendor pin numbers to the PCB pads. I prepared a panel with two adapter boards and a separate solder-paste stencil for the top side. I checked the board connections and manufacturing files.')
page()

h('2.3 Power-circuit calculations',2)
p('I checked the battery-voltage circuit using all four resistors shown in Figure 4. The circuit lowers the battery voltage for the analog-to-digital converter (ADC). R22 and R65 add up to 200 kΩ. When switch U14 is on, R23 and R47 are in parallel. Each is 100 kΩ, so together they are 50 kΩ. Ignoring the small resistance of the switch, the voltage at an 8.4 V battery input is')
p('V<sub>ADC</sub> = V<sub>BAT</sub> × (R23 || R47) / (R22 + R65 + (R23 || R47))<br/>= 8.4 × 50 / (200 + 50) = 1.68 V. &nbsp;&nbsp; (1)','equation')
fig(adc_diagram(),'Figure 4. Battery-voltage sensing circuit with U14 on. Resistor values are in ohms.')
p('The resistance seen by C22 is 200 kΩ || 100 kΩ || 100 kΩ = 40 kΩ. With C22 = 100 nF, the time constant is τ = RC = 4 ms. Waiting 50 ms gives 12.5 time constants. In this simple model, the remaining voltage error after a step is below 0.001%. This only describes the resistor-capacitor circuit. The ADC itself can add error. After soldering, I will compare its readings with a meter.')
p('Each motor driver uses a 4.7 kΩ IPROPI resistor and a 3.3 V reference. The datasheet gives a current-mirror ratio of A<sub>IPROPI</sub> = 450 μA/A [1]. The estimated current limit is')
p('I<sub>TRIP</sub> = V<sub>REF</sub> / (R<sub>IPROPI</sub> A<sub>IPROPI</sub>)<br/>= 3.3 / (4700 × 450 × 10<super>-6</super>) = 1.56 A. &nbsp;&nbsp; (2)','equation')
p('With a 3.2-3.4 V supply, 1% resistor tolerance, and 6% variation in the current-mirror ratio, the calculated limit is 1.413-1.727 A. IMODE is tied low. In this mode, the driver briefly turns off at the current limit and then retries [1]. This is a calculation, not a measured motor current or heat limit. Current limiting also does not replace the firmware stop function.')
p('One power-design issue remains. The DFR0570 output is specified as 3.2-3.4 V, while the UWB documentation gives a 3.3 V maximum. I added a UWB supply jumper and a connection for a separate regulated supply. These allow a power-supply change if needed. They do not, by themselves, solve the voltage mismatch. This board-level power issue still needs to be resolved before connecting the full system.')
page()

h('2.4 Vehicle model',2)
p('I made the first vehicle 3D model and chose the initial part locations. I later made the vehicle smaller and moved the main board and battery. Figure 5 shows the current M07B model in Fusion. Its shell is 232 by 300 mm. The battery is in the center, and the main board is at the rear above the power converter. I moved the board 65 mm back, rotated the battery holder, and added board clips and phone-strap grooves. The printed board clips and motor mounts need further adjustment. I also need to check the space for wires.')
fig(picture(ROOT/'Robot_V1/v0.4/mechanical/minimal_chassis_v7/approved_layout_b/review_assembly.png',300),'Figure 5. My M07B Fusion model. The phone and sensors are at the front, the battery is in the center, and the board is at the rear. This is a CAD view.')
p('The M07B base and mounts have been printed. The main-board clips and motor mounts still need changes. I will adjust these parts and check their fit again before final assembly. The simulator uses an older 160 by 140 mm shell and a 200 by 200 mm collision area. I need to update these sizes and the sensor positions before using the simulation to judge real clearance.')
h('2.5 Network and cameras',2)
p('I designed the network so that one router creates a local area network (LAN) for all ESP32 devices. The host computer and robot controllers use this network. I still need to test delays, lost data, and what happens when a device disconnects.')
p('I set up both the ESP32 camera and phone camera. The phone page lets me change the IP address, port, camera, and resolution. A small program on the computer gets H.264 video through scrcpy [2] and passes it to the browser. The page is hosted at ece445.xpsxp.org. I also made a portable Windows program so the demo can move to another computer. Live preview works. Camera calibration, AprilTag position measurements, and using video to control the vehicle are still unfinished.')
page()

h('2.6 Following and parking code',2)
p("I built the simulator to test the code while waiting for the boards. The controller uses sensor readings with timestamps and speeds from the wheel encoders. It cannot read the simulator's exact robot positions or collision flags. I describe A relative to B using (x, y, ψ). Here, x points forward from B, y points left, and ψ is the difference in heading. The motion equations are")
p('ẋ = v<sub>A</sub> cos ψ - v<sub>B</sub> + ω<sub>B</sub>y<br/>ẏ = v<sub>A</sub> sin ψ - ω<sub>B</sub>x<br/>ψ̇ = ω<sub>A</sub> - ω<sub>B</sub>. &nbsp;&nbsp; (3)','equation')
p('I use an extended Kalman filter to combine the sensor readings. It first predicts motion from wheel data, then updates the estimate using camera position, UWB distance, and suitable ToF readings. The controller runs every 20 ms. It keeps one second of past states so that a delayed reading can be applied at the time it was taken. Wheel-speed updates still use the latest data available at each step. I included the antenna positions and checks that reject readings far from the prediction. ToF updates the estimated position only when the geometry and recent camera data suggest it sees the leader. A nearby object can still cause the robot to slow down.')
p('While A moves, B follows within a loose distance range. When A has nearly stopped for 0.5 s, B starts the parking step. Figure 6 shows the main states. If vision is lost briefly, UWB and wheel data can help the robot keep track of A. The first position estimate still needs a camera reading. On the real vehicle, I plan to use AprilTag position and heading estimates [3]. The current simulator creates noisy position readings instead of processing camera images.')
fig(controller_diagram(),'Figure 6. Main steps in the following and parking code, including recovery and stopping.')
p('I improved the check for collisions while the follower turns near the leader. Checking only the start and end positions can miss a corner hitting the other robot during a turn. The revised controller checks the area covered by the turning body. If it needs more room, it makes a short move before turning and approaching again. This fixed one simulated collision, but can take longer. Old sensor data, a poor position estimate, a close obstacle, or a parking timeout can also trigger SAFE_STOP. The real body size and motor response still need to be checked.')
page()

h('3 Tests and Results')
h('3.1 Board checks and hardware progress',2)
p('On October 29, I compared the schematic connections with the PCB pads and ran the KiCad electrical and layout checks. All 406 main-board pads and 42 adapter-board pads matched the schematics. The normal rule settings reported no errors or missing connections. I also turned on warnings that had been disabled. This showed footprint-name warnings and five small track-to-via endpoint warnings on the main board. I recorded these warnings. These checks cover the design files; they do not show that a soldered board works.')
p('I used ngspice 46 to check the circuit with the selected resistor and capacitor values and simplified component models. All 38 checks in that set passed. At an 8.4 V battery input, 16 combinations of resistor tolerance gave 1.653260-1.707022 V at the ADC, close to Equation (1). These results do not test heat, firmware, radio behavior, or the full power-converter response. A separate vendor simulation failed to converge, so I did not count it as a pass.')
p('Table 1 lists the current state of the hardware I worked on. The camera demo showed that live video works. Driving and following with the assembled vehicle are still to be tested.')
table('Table 1. My hardware progress as of November 4, 2026.',
 ['Part','What I checked','What is still missing'],[
 ['Main PCB','Boards received; soldering has not started.','Power, motor, and stop tests on the assembled board.'],
 ['ESP32 camera','Ran the camera and showed live images at the demo.','Measured image quality, delay, and frame rate.'],
 ['Phone camera','Showed the rear camera in the browser at 1280 × 720, about 30 frames/s.','Camera calibration and using video to control a real vehicle.'],
 ],[79,225,164])
p('For the November 9-12 work, I will focus on the motors, encoders, and cameras. I will check each motor direction and its encoder counts. For the camera, I will calibrate it at a fixed resolution and compare AprilTag position and heading readings with known distances and angles.')
page()

h('3.2 Simulation tests',2)
p('I ran the old and new parking controllers on the same saved cases. A case passes only if it meets the position, heading, stopped-time, and collision checks. I saved the random seeds, settings, and results in the project repository. Table 2 shows the comparison. The 263 cases that already passed took the same time after the change. One recorded-input test took longer: 26.34 s instead of 20.72 s. Making more room to turn caused this delay, but the result was still within the 30 s target.')
table('Table 2. Parking results in simulation.',
 ['Test set','Old code','New code'],[
 ['Same 264 test cases','263 pass; 1 collision','264 pass; 0 collisions'],
 ['Separate 96 test cases','96 pass; 0 collisions','96 pass; 0 collisions'],
 ['Recorded-input test','Pass; 20.72 s','Pass; 26.34 s'],
 ['48 random demo cases','Not run for this set','48 pass; 0 collisions; mean 7.13 s']
 ],[178,132,158])
fig(results_plot(),'Figure 7. Parking time in 48 simulated demo cases on November 3. Range: 6.80-7.40 s; average: 7.13 s.')
p('In the 48 random demo cases, final position error was 2.08-2.23 cm and heading error was 0.27-1.47 degrees. These routes started with visible tags and used limited turns. All 48 passed in the simulator. This does not show the success rate of the real vehicles. I have not yet measured acceleration, wheel slip, network delays, or camera error on the assembled system. The simulated vehicle size also needs updating.')
h('3.3 Remaining hardware tests',2)
p('After soldering, I will inspect the joints and part polarity. With power off, I will check resistance between power and ground. I will then use a current-limited supply with the motors and sensitive sensors disconnected. I will measure the 3.3 V, 5 V, and motor supplies and check reset and motor-enable behavior. Next, I will test one motor at a time with the wheels raised. I will record direction, encoder counts, voltage drops, temperature, and stopping behavior. I will fix power or reset problems before running the vehicle on the floor.')
page()

h('4 Problems and Next Steps')
h('4.1 Progress and schedule',2)
p('I worked on the board, power circuit, vehicle model, network, cameras, and following software. The PCB arrived later than expected, and we have not soldered it yet. Assembly and real-vehicle tests are behind the Design Review plan. While waiting, I improved the board for soldering, changed the vehicle layout, and tested the control code in simulation. This helped me prepare, but hardware testing is still needed.')
p('My next goal is to get one board working and then connect two vehicles. Table 3 shows my plan. If a test fails, I will record the problem, fix it, and adjust the schedule. I will focus on getting two vehicles to work reliably before adding a third.')
table('Table 3. My plan for the next two weeks.',
 ['Dates','My task','What I need to check'],[
 ['Nov. 5-8','Solder one PCB and power it up in steps. Adjust the board clips and motor mounts.','Check joints, supply voltages, and reset before connecting motors. Recheck the fit of the changed clips and mounts.'],
 ['Nov. 9-12','Connect motors, encoders, and cameras.','Check motor direction, encoder counts, and camera readings at known positions. Check supply levels before connecting sensors.'],
 ['Nov. 13-15','Test two-vehicle following, stopping, and parking at low speed.','Measure position, heading, and spacing. Save failed runs and stop-test results. Prepare the mock demo.'],
 ['After Nov. 15','Fix problems, then consider a third vehicle.','Get two vehicles working reliably first.']
 ],[77,174,217])
h('4.2 Safety and ethics',2)
p('The IEEE Code of Ethics asks engineers to protect safety and privacy, report results honestly, and give credit to others [4]. I will start motor tests with the wheels raised, use low speed for floor tests, and keep a power switch within reach. I will check current and temperature before longer runs. I also need to test the full stop function. For camera tests, I will avoid recording bystanders and save only the images needed for testing.')
p("I will clearly state which results come from design checks, simulation, or real hardware. Reusing the phone and replacing only the mounts that need changes can reduce waste. My goal for the next stage is to build a working two-vehicle system and report both its results and its problems.")
page()

h('References')
refs=[
 '[1] Texas Instruments, “DRV8874 H-Bridge Motor Driver With Integrated Current Sense and Regulation,” datasheet SLVSF66A, rev. A, Dec. 2019. [Online]. Available: https://www.ti.com/lit/ds/symlink/drv8874.pdf. [Accessed: Nov. 4, 2026].',
 '[2] Genymobile, “Camera,” scrcpy documentation. [Online]. Available: https://github.com/Genymobile/scrcpy/blob/master/doc/camera.md. [Accessed: Nov. 4, 2026]. Project implementation uses scrcpy server 5.0.1.',
 '[3] AprilRobotics, “AprilTag 3,” implementation and pose-estimation documentation. [Online]. Available: https://github.com/AprilRobotics/apriltag. [Accessed: Nov. 4, 2026].',
 '[4] IEEE, “IEEE Code of Ethics,” reproduced by the IEEE Circuits and Systems Society. [Online]. Available: https://ieee-cas.org/about/ieee-code-ethics. [Accessed: Nov. 4, 2026].'
]
for ref in refs:p(escape(ref),'ref')

doc=ReportDoc(str(PDF),pagesize=(612,792),leftMargin=72,rightMargin=72,topMargin=72,bottomMargin=72,
    title='Individual Progress Report - Multi-Robot Cooperative Localization and Communication Testbed',author='XP Liu',subject='ECE 445 Team 55 individual progress as of November 4, 2026')
doc.multiBuild(story)
(ROOT/'individual-progress-report-2026-11-04/report-text.txt').write_text('\n\n'.join(text_record),encoding='utf-8')
print(PDF)
print('Chapter locations:',doc.chapter_pages[-5:])
