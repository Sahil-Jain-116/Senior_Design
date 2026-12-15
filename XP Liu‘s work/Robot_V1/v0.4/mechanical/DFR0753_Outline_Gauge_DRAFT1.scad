// Outline fit ONLY. Electrical pad positions are unknown.
// APPROXIMATE from official ruler photograph; await caliper measurement
// Units: mm. Print at 100 percent, flat on z=0, without supports.
outer=[22.4, 26.4, 2.4];
inner=[18.4, 22.4, 4.4];
difference() {
  union() { cube(outer); translate([8.2,26.4,0]) cube([6,3,2.4]); }
  translate([2.0,2.0,-1]) cube(inner);
  for (n=[0:1]) translate([3+n*2,25.299999999999997,1.75]) cube([.8,1.1,.65]);
}
