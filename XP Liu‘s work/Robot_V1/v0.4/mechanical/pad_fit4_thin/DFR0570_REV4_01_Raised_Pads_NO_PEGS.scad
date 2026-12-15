// Units mm. Raised pad test coupon; no locating pegs.
// Module 22 x 16; photo-derived pad geometry.
// CAD Y-down to printable Y-up; STL additionally includes raised digits.
translate([0,28,0]) mirror([0,1,0]) union() {
difference() { cube([34,28,0.6]); translate([5.75,5.75,0.39999999999999997]) difference() { cube([22.5,16.5,.3]); translate([.5,.5,-.1]) cube([21.5,15.5,.5]); } }
translate([24.5,6.050000000000001,0.6]) cube([5.1,5.5,0.4]);
translate([24.5,16.45,0.6]) cube([5.1,5.5,0.4]);
translate([4.4,6.050000000000001,0.6]) cube([5.1,5.5,0.4]);
translate([4.4,16.45,0.6]) cube([5.1,5.5,0.4]);
}
