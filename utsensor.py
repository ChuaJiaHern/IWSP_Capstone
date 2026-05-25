import time
import requests
import RPi.GPIO as GPIO

TRIG = 23
ECHO = 24
pause_api = "http://10.7.5.88:8080/gs-robot/cmd/pause_task_queue"
payload = {}
headers = {}

def setup():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(TRIG, GPIO.OUT)
    GPIO.setup(ECHO, GPIO.IN)

    GPIO.output(TRIG, False)
    time.sleep(0.2)  # sensor settle time

def read_distance_cm(timeout_s=0.02):
    # Trigger a 10us pulse
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)

    start_time = time.time()

    # Wait for ECHO to go HIGH
    while GPIO.input(ECHO) == 0:
        if time.time() - start_time > timeout_s:
            return None
    pulse_start = time.time()

    # Wait for ECHO to go LOW
    while GPIO.input(ECHO) == 1:
        if time.time() - pulse_start > timeout_s:
            return None
    pulse_end = time.time()

    pulse_duration = pulse_end - pulse_start  # seconds

    # Speed of sound ~34300 cm/s; distance = (time * speed)/2
    distance_cm = (pulse_duration * 34300) / 2
    return distance_cm

def main():
    setup()
    try:
        while True:
            d = read_distance_cm()
            if d is None:
                print("Out of range / timeout")
            else:
                print(f"{d:.2f} cm")
                #if dist <= 3cm , call API to pause robot
                if d<=3:
                 res = requests.request("GET",pause_api,headers=headers, data=payload)
            time.sleep(0.5)
    finally:
        GPIO.cleanup()

if __name__ == "__main__":
    main()
