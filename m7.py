import RPi.GPIO as GPIO
import time

# =========================
# CONFIGURABLE VARIABLES
# =========================
TRIG_PIN = 23          # GPIO pin connected to TRIG
ECHO_PIN = 24          # GPIO pin connected to ECHO
BIN_HEIGHT_CM = 25     # Total height of the bin
CHECK_INTERVAL = 5     # Seconds between measurements
LEVEL_STEP = 20        # Round fill to nearest 20%

# =========================
# GPIO SETUP
# =========================
GPIO.setmode(GPIO.BCM)
GPIO.setup(TRIG_PIN, GPIO.OUT)
GPIO.setup(ECHO_PIN, GPIO.IN)
GPIO.output(TRIG_PIN, False)
time.sleep(2)  # Allow sensor to settle

# =========================
# FUNCTIONS
# =========================
def measure_distance():
    # Send trigger pulse
    GPIO.output(TRIG_PIN, True)
    time.sleep(0.00002)  # ?20 ?s trigger for JSN-SR04T
    GPIO.output(TRIG_PIN, False)

    pulse_start = time.time()
    pulse_end = time.time()

    # Wait for echo HIGH
    while GPIO.input(ECHO_PIN) == 0:
        pulse_start = time.time()
    # Wait for echo LOW
    while GPIO.input(ECHO_PIN) == 1:
        pulse_end = time.time()

    pulse_duration = pulse_end - pulse_start
    distance_cm = (pulse_duration * 34300) / 2  # Speed of sound in cm/s
    return distance_cm

def calculate_fill(distance):
    # Clip distance
    if distance > BIN_HEIGHT_CM:
        distance = BIN_HEIGHT_CM
    if distance < 0:
        distance = 0
    fill_percent = (BIN_HEIGHT_CM - distance) / BIN_HEIGHT_CM * 100
    snapped = round(fill_percent / LEVEL_STEP) * LEVEL_STEP
    return fill_percent, snapped

# =========================
# MAIN LOOP
# =========================
try:
    while True:
        dist = measure_distance()
        raw_fill, level = calculate_fill(dist)
        print(f"Distance: {dist:.1f} cm | Raw Fill: {raw_fill:.1f}% | Level: {level}%")
        time.sleep(CHECK_INTERVAL)

except KeyboardInterrupt:
    print("Stopped by user")
    GPIO.cleanup()
