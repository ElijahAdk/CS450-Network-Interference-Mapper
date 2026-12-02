#!/usr/bin/env python3
import json
import mysql.connector
import os
import socket
import sys
import time
import traceback
from datetime import datetime, timezone

HOST_IP = os.getenv("HOST_IP")  # the IP of this Logger service's physical host
#HOST_IP = "0.0.0.0"
# Because each Poller service is configured to share the physical host's network and each Logger service publishes a physical port on the host,
# the Logger service can simply bind a listening socket to the 127.0.0.1 loopback address to accept incoming connections from the Poller service.
#HOST_NAME = "logger"  # the hostname of this Logger service's container
HOST_PORT = 41000  # the port that the Logger service listens on

# INSERT query for inserting data values into this Logger service's database table.
#insert_query = """
    #INSERT INTO `{}` (timestamp, link_quality, signal_level, magnet_x, magnet_y, magnet_z)
    #VALUES (%s, %s, %s, %s, %s, %s)
#"""
insert_query = """
    INSERT INTO `{}` (timestamp, signal_level, magnet_x, magnet_y, magnet_z)
    VALUES (%s, %s, %s, %s, %s)
"""

# Retrieve the NAS MariaDB connection configuration information from the Docker config file and the Docker secrets. We use a Docker config file and Docker secrets to avoid hard-coding the IP address of the NAS, the name of our assigned database, and the log-in credentials needed to access the database (i.e. username and password).
def get_database_config():
    # Read the config file to get the NAS IP address and database name.
    with open("/app/config.json", "r") as f:
        config = json.load(f)
    # Check that the config file could be read successfully. If so, check that the stored information was successfully extracted.
    if not config:
        print("Config file could not be read.", flush=True)
        sys.exit(1)
    else:
        if not config["nas_ip"]:
            print("NAS IP address could not be retrieved from the config file.", flush=True)
            sys.exit(1)
        elif not config["database"]:
            print("Database name could not be retrieved from the config file.", flush=True)
            sys.exit(1)

    # Retrieve the database username and password from Docker secrets.
    with open("/run/secrets/nas_username", "r") as f:
        username = f.read().strip()
    with open("/run/secrets/nas_password", "r") as f:
        password = f.read().strip()

    # Check that the username and password were successfully retrieved from the Docker secrets.
    if not username:
        print("Database username could not be found.", flush=True)
        sys.exit(1)
    elif not password:
        print("Database password could not be found.", flush=True)
        sys.exit(1)

    # Return a dictionary object containing the retrieved information.
    return {
        "host": config["nas_ip"],
        "port": 3306,
        "database": config["database"],
        "user": username,
        "password": password
    }

def main():
    print("Logger starting...", flush=True)

    try:
        # Get the configuration information needed to access the NAS.
        print("Retrieving configuration information...", flush=True)
        DB_CONFIG = get_database_config()
        print("Configuration information successfully retrieved!", flush=True)

        # Create and bind a socket to use for communication with the Data Polling service.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as data_socket:
            data_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            #data_socket.bind((HOST_IP, HOST_PORT))
            data_socket.bind(("0.0.0.0", HOST_PORT))

            # Listen for incoming connections.
            data_socket.listen()

            # This loop allows the Poller to reconnect to the Logger if the connection is closed unexpectedly.
            while True:
                try:
                    # Accept an incoming connection.
                    print(f"Waiting for an incoming connection on Port {HOST_PORT}...", flush=True)
                    data_conn, data_addr = data_socket.accept()

                    with data_conn:
                        print(f"Connection accepted from {data_addr}.", flush=True)

                        # This buffer is used to store transmissions received from the Poller service.
                        buffer = ""

                        # Continuously check if any new data has been received.
                        while True:
                            # Read any available bytes from the socket's buffer.
                            data_bytes = data_conn.recv(4096)
                            print("Data received from Poller. Processing...", flush=True)

                            # Check if the connection has been closed (which causes socket.recv() to return an empty bytes object).
                            if not data_bytes:
                                break

                            # Read the received bytes into a buffer.
                            buffer += data_bytes.decode("utf-8")

                            # Continue looping if as long as there are any unread transmissions still in the buffer.
                            while "\n" in buffer:
                                # Split the buffer according to newline characters. data_string is given a string containing the first complete transmission in the buffer; buffer retains the remaining contents.
                                data_string, buffer = buffer.split("\n", 1)

                                # If the first transmission in the buffer is just whitespace, move on to the next transmission.
                                if not data_string.strip():
                                    continue
                                # Otherwise, extract the transmitted data.
                                print("Complete transmission received. Extracting data...", flush=True)
                                data_vals = data_string.split()

                                # If the transmission does not contain the correct number of data values, then move on to the next transmission.
                                if len(data_vals) != 4:
                                    print(f"Invalid data received: {data_string}\nTransmission discarded.", flush=True)
                                    continue
                                #print(f"Timestamp: {time.strftime('%X')}\nLink Quality: {data_vals[0]}/70\nSignal Level: {data_vals[1]} dBm\nMagnetometer: ({data_vals[2]} µT, {data_vals[3]} µT, {data_vals[4]} µT)")
                                print(f"Timestamp: {time.strftime('%X')} | Signal Level: {data_vals[0]} dBm | Magnetometer: ({data_vals[1]} µT, {data_vals[2]} µT, {data_vals[3]} µT)", flush=True)

                                # Connect to the NAS database and create a cursor to interact with this Logger service's database table.
                                try:
                                    print("Connecting to NAS MariaDB...", flush=True)
                                    with (mysql.connector.connect(**DB_CONFIG) as nas_conn, nas_conn.cursor() as nas_cursor):
                                        print("Connected to NAS MariaDB. Attempting to insert received data...", flush=True)

                                        # Execute the INSERT query to create a new record to store the received data.
                                        #print(HOST_IP.replace(".", "_"))
                                        #if data_vals[0] is not None:
                                            #nas_cursor.execute(insert_query.format("project_data_" + HOST_IP.replace(".", "_")), (datetime.now(timezone.utc), int(data_vals[0]), int(data_vals[1]), float(data_vals[2]), float(data_vals[3]), float(data_vals[4])))
                                        #else:
                                            #nas_cursor.execute(insert_query.format("project_data_" + HOST_IP.replace(".", "_")), (datetime.now(timezone.utc), None, int(data_vals[1]), float(data_vals[2]), float(data_vals[3]), float(data_vals[4])))
                                        nas_cursor.execute(insert_query.format("project_data_" + HOST_IP.replace(".", "_")), (datetime.now(timezone.utc), int(data_vals[0]), float(data_vals[1]), float(data_vals[2]), float(data_vals[3])))
                                        nas_conn.commit()
                                        print("Data inserted successfully. Disconnecting from NAS MariaDB.", flush=True)
                                        # We can disconnect from the NAS between queries to conserve the NAS's resources, especially since these queries are performed relatively infrequently (i.e. one query every 5+ seconds).
                                # If an error occurred regarding the NAS, report the error.
                                except mysql.connector.Error as err:
                                    print(f"[ERROR] Database error: {err}", flush=True)
                                    continue
                except ConnectionError as err:
                    print(f"{err}", flush=True)
                    continue
    except KeyboardInterrupt:
        print("Logger shutting down.", flush=True)
        exit(0)
    except Exception as err:
        print(f"[FATAL ERROR] {err}", flush=True)
        traceback.print_exc()
        sys.exit(1)
if __name__ == "__main__":
    main()
