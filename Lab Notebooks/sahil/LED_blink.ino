const int LED = 2; //GPIO2

void setup() {
  // put your setup code here, to run once:
  pinMode(LED, OUTPUT);
}

void loop() {
  // put your main code here, to run repeatedly:
  digitalWrite(LED, HIGH);  // Turn the LED on
  delay(1000);              // Wait for 500 ms

  digitalWrite(LED, LOW);   // Turn the LED off
  delay(1000);              // Wait for 500 ms
}
