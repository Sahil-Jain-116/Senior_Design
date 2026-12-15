SUPERSEDED DRAFT - NOT THE CURRENT DESIGN OR A BUILT MODEL
The rotated-PCB proposal below was rejected before execution. Follow
LATEST_DECISIONS.txt and power_fit_v1/README.txt for current work.

M07 COMPACT CHASSIS - DESIGN REVIEW BEFORE MODEL BUILD
2026-11-03. Units mm. Printing deferred by the user.

Latest user decisions supersede the M06 integral power seats and mixed Tag sizes.
The previous M06 print was canceled by the user. Do not submit any print job.

DIMENSIONED PACKAGING PROPOSAL
Coordinates: X left/right, negative Y front, Z above flat chassis underside.
Deck: X -113..113, Y -140..127, thickness 3. Integral shell ears reach X +/-121.4.
Shell envelope: 242.8 wide x 279.8 long, including integral small-Tag rails.
M06 shell: 270.8 x 321.8. Proposed footprint reduction approximately 22%.
Motor gearbox center X +/-72, wheel axle Y -73, Z18.65 nominal.
Wheel centers X +/-98; D65 x25. Nominal ground Z-13.85. Hub offset unmeasured.
Main PCB: rotate +90 degrees in plan, center (0,-21), 120 wide x140 long.
Four straight posts at X +/-56, Y -87/45; PCB underside Z52.
Phone: retain adjustable shoes at X +/-72, saddle Z18, tall back top Z83.
Example phone 165x75x12 remains unmeasured. Keep its rear camera facing front.
Front sensors move 5 mm rearward; header access remains modeled separately.
Caster saddle moves 88 mm forward, footprint X +/-32, Y24..70, under main PCB.
Battery plate: 84 across X x43 along Y, X-99..-15, Y79..122, installed Z5..76.
Converter: nominal 70 across X x39 along Y, X19..89, Y79..118, Z5..37.
Battery tray has two lateral positions, 5 mm pitch, moving outward from nominal.
Converter tray has three lateral positions, 5 mm pitch, moving outward.
UWB support centers X +/-94, Y55; antenna extension stays above Tag rails.
Rear camera PCB at Y118..120, with central open rear-header corridor.
Tag carriers: six small 68.5x68.5 carriers; detection square50, white field62.5.
Front centers (+/-80,-146,36), rear (+/-70,129,36), sides (+/-119,65,36).
Preserve the existing small carrier thickness3.2 and full R07 retaining-lip section.
Existing front small Tags remain usable. Side/rear IDs need new small carriers and
matching inlays; old large Tags and their original files are preserved unchanged.
Update every Tag size/extrinsic record. Small-Tag range has not been measured.

THIRTEEN PRINTED PARTS AND REASONS FOR SEPARATION
1 chassis: flat deck, straight PCB posts, motor docks, generic power locating keys,
  pin holes, sensor guides and shell seats integral.
2 motor trays: retain vendor-specific seat fit and allow real fit correction.
2 motor covers: removable access to install motors, print roof-down; no motor ties.
1 caster saddle: replaceable to correct the unmeasured real caster flange/height.
2 phone shoes: width adjustment for different phones and flat-side printing.
2 UWB posts: flat printing and replaceability; electronics stay on the chassis.
1 Tag shell: all six sets of rails/uprights integral; lift off for servicing.
1 battery tray +1 converter tray: independently adjustable, removable and replaceable
  without rebuilding the chassis when the power hardware or connector changes.

POWER RETENTION
Each tray bears directly on the deck. Two shallow rectangular keys in long tray
slots prevent yaw while allowing lateral indexing. Two vertical 1.75 filament pins
through nominal2.1 bores retain the tray. Broad bearing faces carry load.
Low locating walls and two removable hook-and-loop straps retain each purchased
device; there are no device-specific battery/converter walls on the chassis.
Strap slots are accessible after removing the independent tray. Do not run straps
across battery contacts, release latches, converter terminals or cooling openings.
Pin fit, formed heads and exact strap routing require physical confirmation.

STATUS
This initial review is a packaging target, not a verified minimum or print release.
Native interference checks and updated exports follow. Hardware is not scaled.
