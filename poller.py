#!/usr/bin/env python3
import os
import re
import socket
import subprocess
import time
import traceback
from sense_hat import SenseHat

# --- Constants ---
HOST_IP = os.getenv("HOST_IP")  # the IP of this Poller service's physical host; the HOST_IP environment variable is supplied through Docker
LOGGER_PORT = 41001  # the port that the Logger service is listening on
POLL_INTERVAL = 10.0  # the desired number of seconds between data-polling cycles
# POLL_INTERVAL is used to ensure that data is collected in a consistent, periodic manner without flooding the network with data and database INSERT requests.

def main():
    print("Poller starting...", flush=True)

    # This loop allows the Poller service to try to reconnect to the Logger service if the connection is refused or closed unexpectedly.
    while (True):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as data_stream:
                # Connect to the Logger service.
                print(f"Connecting to {HOST_IP}:{LOGGER_PORT}...", flush=True)
                data_stream.connect((HOST_IP, LOGGER_PORT))
                print("Connected successfully!", flush=True)

                # Initialize an object to represent the host Sense HAT Raspberry Pi.
                sensehat = SenseHat()

                # next_cycle tracks the target start time of the next polling cycle.
                # However, it is initialized to the current time so that data polling can begin immediately.
                next_cycle = time.monotonic()

                # This loop encompasses the polling cycles, which continue forever until the system is forcefully terminated.
                while True:
                    # Get the time of the current cycle.
                    curr_cycle = time.monotonic()

                    # Check if it is time to perform the next polling cycle.
                    if curr_cycle >= next_cycle:
                        print(f"Tick at {time.strftime('%X')}", flush=True)

                        # --- Wi-Fi Metrics ---

                        # Get the current Wi-Fi Signal Strength metric using the 'iw' command.
                        print("Gathering Wi-Fi data...", flush=True)
                        raw_iw_output = subprocess.run(['iw', 'dev', 'wlan0', 'link'], capture_output=True, text=True)

                        # Extract only the desired line of output (containing the Signal Strength) from the raw 'iw' output.
                        desired_iw_output = re.findall(r"signal: -?[0-9]+ dBm", raw_iw_output.stdout)

                        # Retrieve the Signal Strength metric from the extracted output line.
                        wifi_signal_data = re.findall(r"-?[0-9]+", desired_iw_output[0])[0]
                        print(f"Signal Level: {wifi_signal_data} dBm", flush=True)

                        # --- Magnetometer Data ---
                        # Retrieve the current magnetic field readings from the on-board magnetometer

                        # Get the X-, Y-, and Z-axis magnetometer readings.
                        print("Gathering magnetometer data...", flush=True)
                        raw_magnet_data = sensehat.get_compass_raw()
                        magnet_x = raw_magnet_data['x']
                        magnet_y = raw_magnet_data['y']
                        magnet_z = raw_magnet_data['z']
                        print(f"X: {magnet_x:.6f} µT | Y: {magnet_y:.6f} µT | Z: {magnet_z:.6f} µT", flush=True)

                        # --- Data Output ---
                        # Send the retrieved data to the Logger service.

                        data_string = f"{wifi_signal_data} {magnet_x:.6f} {magnet_y:.6f} {magnet_z:.6f}"
                        print(f"Sending data to Logger: \"{data_string}\"", flush=True)
                        data_stream.sendall((data_string + "\n").encode('utf-8'))
                        print("Data sent successfully!", flush=True)

                        # Schedule the next poll cycle based on the current cycle's target
                        next_cycle += POLL_INTERVAL
                    # End of the poll-cycle code.

                    # Calculate how long we still need to wait before beginning the next poll cycle.
                    sleep_time = next_cycle - time.monotonic()

                    # Sleep until the next poll cycle's target time. If sleep_time is zero, then we are right on time for the next cycle and do not need to wait. If sleep_time is negative, then we need to start the next cycle immediately to catch up.
                    if sleep_time > 0:
                        time.sleep(sleep_time)
        except ConnectionError as err:
            print(f"{err}", flush=True)
            continue
        except KeyboardInterrupt:
            print("Poller shutting down.", flush=True)
            exit(0)
        except Exception as err:
            print(f"[FATAL ERROR] {err}", flush=True)
            traceback.print_exc()
            sys.exit(1)
if __name__ == "__main__":
    main()
