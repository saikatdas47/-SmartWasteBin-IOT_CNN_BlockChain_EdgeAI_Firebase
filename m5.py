import RPi.GPIO as GPIO
import time

servo_pin = 13  # GPIO13 (BCM numbering)

GPIO.setmode(GPIO.BCM)
GPIO.setup(servo_pin, GPIO.OUT)

pwm = GPIO.PWM(servo_pin, 50)  # 50Hz
pwm.start(0)

def set_angle(angle):
    duty = 2.5 + (angle / 18)   
    pwm.ChangeDutyCycle(duty)
    time.sleep(0.5)  # allow servo to move
    pwm.ChangeDutyCycle(0)

try:
    while True:
        # Open (180 degrees)
        print("Opening...")
        set_angle(180)

        # Hold open for N seconds
        time.sleep(2)   # change 5 to any predefined seconds

        # Close (0 degrees)
        print("Closing...")
        set_angle(0)

        # Wait before next cycle
        time.sleep(2)

except KeyboardInterrupt:
    pwm.stop()
    GPIO.cleanup()
