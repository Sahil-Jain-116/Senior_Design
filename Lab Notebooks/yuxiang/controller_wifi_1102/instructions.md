// Aggressive VL53L4CD filtering
const uint16_t MIN_TRUSTED_MM = 30;
const uint16_t MAX_TRUSTED_MM = 600;

// Starting thresholds; tune from real measurements.
// ST's usual defaults are approximately
// 1024 kcps signal and 15 mm sigma.
const uint16_t MIN_SIGNAL_KCPS = 3000;
const uint16_t MAX_SIGMA_MM = 10;
const uint8_t MIN_SIGNAL_AMBIENT_RATIO = 25;

// Three consistent samples required for a new target
const uint8_t REQUIRED_GOOD_READINGS = 3;
const uint16_t MAX_SAMPLE_DIFFERENCE_MM = 35;

the above parameters are important to using this model of ToF effectively. These aggressively remove potentially unreliable readings, which can occur if the obstacle is too far away or too close. After testing with various lighting conditions and surfaces, it can usually get a reasonably accurate reading up to 60cm. When the obstacle is slightly more than 60cm away at x cm, the ToF can return a value of approximately 60-2x, and if more lenient parameters are used, the program would mistakenly identify these readings as valid, thinking there is an obstacle very close in front and stopping the robot.
