// Outline fit ONLY. Electrical pad positions are unknown.
// DFRobot specified 16.5 x 22 mm
// Units: mm. Print at 100 percent, flat on z=0, without supports.
outer=[26.4, 20.9, 2.4];
inner=[22.4, 16.9, 4.4];
difference() {
  union() { cube(outer); translate([10.2,20.9,0]) cube([6,3,2.4]); }
  translate([2.0,2.0,-1]) cube(inner);
  for (n=[0:0]) translate([3+n*2,19.799999999999997,1.75]) cube([.8,1.1,.65]);
}
