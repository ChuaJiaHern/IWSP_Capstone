import RPi.GPIO as GPIO
import time

BUTTON = 17
#RELAY = 27

GPIO.setmode(GPIO.BCM)

# Button uses internal pull-up
GPIO.setup(BUTTON, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# Relay output
#GPIO.setup(RELAY, GPIO.OUT)

# ---- Start with relay ON ----
relay_state = True
#GPIO.output(RELAY, relay_state)

print("System started. Relay ON")

try:
    while True:
        if relay_state == True:
           print("Relay ON")
        else: print("Relay OFF")

        if GPIO.input(BUTTON) == GPIO.LOW:   # button pressed

            relay_state = not relay_state   # toggle relay
           # GPIO.output(RELAY, relay_state)

            if relay_state:
                print("Relay ON")
            else:
                print("Relay OFF")

            time.sleep(0.3)   # debounce delay

        time.sleep(0.01)

except KeyboardInterrupt:
    GPIO.cleanup()
