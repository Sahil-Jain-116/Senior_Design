// Units mm. Raised pad test coupon; no locating pegs.
// Module 24.5 x 20; pad geometry matches the KiCad footprint.
union() {
difference() { cube([36.5,32,1.6]); translate([5.75,5.75,1.4]) difference() { cube([25.0,20.5,.3]); translate([.5,.5,-.1]) cube([24.0,19.5,.5]); } }
translate([6.0,4.6,1.6]) cube([3.2,4.2,.4]);
translate([11.600000000000001,4.6,1.6]) cube([2.4,4.2,.4]);
translate([14.200000000000001,4.6,1.6]) cube([2.4,4.2,.4]);
translate([19.0,4.6,1.6]) cube([3.2,4.2,.4]);
}
