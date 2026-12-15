// Units mm. Raised pad test coupon; no locating pegs.
// Module 24.5 x 20; photo-derived pad geometry.
// CAD Y-down to printable Y-up; STL additionally includes raised digits.
translate([0,32,0]) mirror([0,1,0]) union() {
difference() { cube([36.5,32,0.6]); translate([5.75,5.75,0.39999999999999997]) difference() { cube([25.0,20.5,.3]); translate([.5,.5,-.1]) cube([24.0,19.5,.5]); } }
translate([6.0,4.6,0.6]) cube([3.2,4.2,0.4]);
translate([11.600000000000001,4.6,0.6]) cube([2.4,4.2,0.4]);
translate([14.200000000000001,4.6,0.6]) cube([2.4,4.2,0.4]);
translate([19.0,4.6,0.6]) cube([3.2,4.2,0.4]);
translate([27.799999999999997,23.2,0.6]) cube([3.2,4.2,0.4]);
}
