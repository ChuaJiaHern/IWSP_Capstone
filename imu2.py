from mpu6050 import mpu6050
import math
import numpy as np
import time
from collections import deque
import csv
import os

# ── Configuration ──────────────────────────────────────────────────────────────
SAMPLE_RATE      = 100          # Hz  (loop target)
WINDOW_SECONDS   = 5            # seconds of data per FFT analysis
WINDOW_SIZE      = SAMPLE_RATE * WINDOW_SECONDS   # 500 samples
ANALYSIS_EVERY   = SAMPLE_RATE  # run FFT every 1 second (100 new samples)
ALPHA            = 0.98         # complementary filter coefficient
LOG_FILE         = "vibration_log.csv"
# ──────────────────────────────────────────────────────────────────────────────

sensor = mpu6050(0x68)

# Rolling buffers — hold the last WINDOW_SIZE samples
x_buf  = deque(maxlen=WINDOW_SIZE)
y_buf = deque(maxlen=WINDOW_SIZE)
z_buf = deque(maxlen=WINDOW_SIZE)

# CSV log setup
write_header = not os.path.exists(LOG_FILE)
log_f  = open(LOG_FILE, "a", newline="")
writer = csv.writer(log_f)
if write_header:
    writer.writerow([
        "timestamp",
        "dominant_freq_roll_hz", "dominant_freq_pitch_hz",
        "peak_power_roll",       "peak_power_pitch",
    ])

# State
roll  = 0.0
pitch = 0.0
samples_since_analysis = 0
start_time = time.time()

print(f"Sampling at {SAMPLE_RATE} Hz | FFT window = {WINDOW_SECONDS}s | "
      f"Analysis every {ANALYSIS_EVERY/SAMPLE_RATE:.1f}s")
print("Press Ctrl+C to stop.\n")


def compute_dominant_freq(buffer, sample_rate):
    """Return dominant frequency (Hz) and its power from a 1-D buffer."""
    arr = np.array(buffer)
    arr = arr - np.mean(arr)                       # detrend (remove DC)
    window   = np.hanning(len(arr))
    fft_vals = np.fft.rfft(arr * window)           # rfft: only positive freqs
    power    = np.abs(fft_vals) ** 2
    freqs    = np.fft.rfftfreq(len(arr), 1.0 / sample_rate)

    # Ignore DC bin (index 0) — not a vibration frequency
    peak_idx  = np.argmax(power[1:]) + 1
    return freqs[peak_idx], power[peak_idx]


dt = 1.0 / SAMPLE_RATE

try:
    while True:
        loop_start = time.time()

        # ── 1. Read sensor ────────────────────────────────────────────────────
        accel = sensor.get_accel_data()
        gyro  = sensor.get_gyro_data()

        ax = float(accel['x'])
        ay = float(accel['y'])
        az = float(accel['z'])

        # Gyro from mpu6050 lib is already in deg/s on most builds;
        # if yours returns rad/s, multiply by (180/pi) here.
        gx = float(gyro['x'])   # deg/s
        gy = float(gyro['y'])   # deg/s

        # ── 2. Sensor fusion (complementary filter) ───────────────────────────
        #accel_roll  = math.atan2(ay, az)                              * (180.0 / math.pi)
        #accel_pitch = math.atan2(-ax, math.sqrt(ay**2 + az**2))      * (180.0 / math.pi)

        # Integrate gyro
        #roll  += gx * dt + math.sin(math.radians(roll))  * math.tan(math.radians(pitch)) * gy * dt
       # pitch += math.cos(math.radians(roll)) * gy * dt

        # Blend with accelerometer
        #roll  = ALPHA * roll  + (1.0 - ALPHA) * accel_roll
        #pitch = ALPHA * pitch + (1.0 - ALPHA) * accel_pitch

        # ── 3. Append to buffers ──────────────────────────────────────────────
        x_buf.append(ax)
        y_buf.append(ay)
        z_buf.append(az)
        samples_since_analysis += 1

        # ── 4. Frequency analysis (once per ANALYSIS_EVERY samples) ──────────
        if (samples_since_analysis >= ANALYSIS_EVERY
                and len(x_buf) == WINDOW_SIZE):

            samples_since_analysis = 0
            elapsed = time.time() - start_time

            freq_x,  pwr_roll  = compute_dominant_freq(x_buf,  SAMPLE_RATE)
            freq_y, pwr_pitch = compute_dominant_freq(y_buf, SAMPLE_RATE)
            freq_z, pwr_pitch = compute_dominant_freq(z_buf, SAMPLE_RATE)

            print(f"[{elapsed:7.1f}s]  "
                  f"Acc x: {freq_x:5.2f} Hz (power={pwr_roll:.1f})  |  "
                  f"Acc y: {freq_y:5.2f} Hz (power={pwr_pitch:.1f})" )

            writer.writerow([
                round(elapsed, 2),
                round(freq_x,  3), round(freq_y,  3), round(freq_z,  3)
                round(pwr_roll,   1), round(pwr_pitch,   1),
            ])
            log_f.flush()

        # ── 5. Pace the loop to SAMPLE_RATE ──────────────────────────────────
        elapsed_loop = time.time() - loop_start
        sleep_time   = dt - elapsed_loop
        if sleep_time > 0:
            time.sleep(sleep_time)

except KeyboardInterrupt:
    print("\nStopped. Log saved to:", LOG_FILE)
finally:
    log_f.close()







