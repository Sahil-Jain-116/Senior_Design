// Units mm. Raised pad test coupon; no locating pegs.
// Module 22 x 16; pad geometry matches the KiCad footprint.
union() {
difference() { cube([34,28,1.6]); translate([5.75,5.75,1.4]) difference() { cube([22.5,16.5,.3]); translate([.5,.5,-.1]) cube([21.5,15.5,.5]); } }
translate([24.5,6.050000000000001,1.6]) cube([5.1,5.5,.4]);
translate([24.5,16.45,1.6]) cube([5.1,5.5,.4]);
translate([4.4,6.050000000000001,1.6]) cube([5.1,5.5,.4]);
translate([4.4,16.45,1.6]) cube([5.1,5.5,.4]);
}
