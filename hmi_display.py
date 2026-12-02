import docker
import ipaddress
import json
import mysql.connector
#import os
#import socket
import sys
import time
from mysql.connector import Error

poll_interval = 5.0

# Set how many of the newest records for each table to display.
records_to_display = 3

# Get the IP addresses of each Sense HAT Pi.
def get_sense_hat_ips() -> list[str]:
    try:
        client = docker.from_env()
        worker_ips = []

        # Retrieve all nodes in the Docker Swarm.
        nodes = client.nodes.list()

        # Check each node in the cluster.
        for node in nodes:
            # Retrieve the node's attributes.
            node_info = node.attrs

            # Only include active worker nodes that are ready.
            if ((node_info["Spec"]["Role"] == "worker") and (node_info["Spec"]["Availability"] == "active") and (node_info["Status"]["State"] == "ready")):
                # Retrieve the worker's advertised physical IP address.
                ip = node_info["Status"]["Addr"]

                # Validate the IP address.
                ipaddress.IPv4Address(ip)

                # Add the IP address to the list.
                worker_ips.append(ip)

        client.close()
        return worker_ips
    except Exception as error:
        print(f"Unable to retrieve Docker Swarm worker IPs: {error}", flush=True)
        return []

# Generate the database table names using the physical worker IP addresses.
sensor_tables = [
    "project_data_" + ip.replace(".", "_")
    for ip in get_sense_hat_ips()
]

"""def get_sense_hat_ips() -> list[str]:
    hostname = f"tasks.network_interference_mapper_logger"
    try:
        # AF_INET filters for IPv4 addresses; SOCK_STREAM prevents duplicate entries per protocol
        results = socket.getaddrinfo(hostname, None, socket.AF_INET, socket.SOCK_STREAM)

        # Extract the unique IP addresses from the sockaddr tuple
        return list({res[4][0] for res in results})
    # If the Docker DNS lookup failed, we cannot access the appropriate database tables later on, so we should terminate early.
    except socket.gaierror as e:
        print(f"DNS lookup failed for {hostname}: {e}")
        sys.exit(1)

# Define the tables to query from the NAS.
sensor_tables = []
for ip in get_sense_hat_ips():
    sensor_tables.append("project_data_table_" + ip.replace(".", "_"))"""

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

# Connect to the NAS using configuration information.
class NASConnection:

    def __init__(self):
        self.config = get_database_config()

    def connect(self):
        return mysql.connector.connect(
            **self.config,
            connect_timeout= 3
        )

nas = NASConnection()

# Ask database tables for # of new entries based on records_to_display.
def request_sensor_data(connection):
    results = {}

    # Query each sensor table for the newest records.
    for table in sensor_tables:
        try:
            select_query = f"""SELECT * FROM `{table}` ORDER BY `timestamp` DESC LIMIT %s"""

            cursor = connection.cursor(dictionary=True)
            cursor.execute(select_query, (records_to_display,))
            results[table] = cursor.fetchall()
            cursor.close()

        except Error as error:
            print(f"Error querying {table}: {error}", flush=True)
            results[table] = []
            
    return results

# Table that displays on the HMI.
def display_table(results):

    # Clear terminal
    print("\033[2J\033[H", end="", flush=True)

    print("\nDATA MONITORING SYSTEM", flush=True)
    print(f"\nLast updated: {time.strftime('%Y-%m-%d %H:%M:%S')}", flush=True)
    print(f"\n" + "=" * 105, flush=True)

    for table, records in results.items():

        # For each table.
        print("\n", flush=True)
        print(f"Data from: {table}", flush=True)

        # Column headers
        print(
            f"{'Timestamp':<25}"
            f"{'Link Quality':<16}"
            f"{'Signal Level':<16}"
            f"{'Magnet X':<15}"
            f"{'Magnet Y':<15}"
            f"{'Magnet Z':<15}",
            flush=True
        )
        print(f"-" * 105, flush=True)

        if not records:
            print("No records available.", flush=True)
            continue

        # For each entry in the table.
        for record in records:

            # Entries
            print(
                f"{str(record['timestamp']):<25}"
                f"{str(record['link_quality']) + '/70':<16}"
                f"{str(record['signal_level']) + ' dBm':<16}" 
                f"{str(record['magnet_x']) + ' uT':<15}" 
                f"{str(record['magnet_y']) + ' uT':<15}"
                f"{str(record['magnet_z']) + ' uT':<15}",
                flush=True
            )
        print(f"\n" + "_" * 105, flush=True)

    # Then we wait for the cycle to start again.
    print("\n" + "=" * 105, flush=True)
    print(f"\nRefreshing in {poll_interval} seconds...", flush=True)

def main():

    # Indicates that hmi_display.py is running.
    print("Starting Monitoring System...", flush=True)

    try:
        while True:
            connection = None

            # Connect to NAS, poll data from tables, then display results.
            try:
                connection = nas.connect()
                results = request_sensor_data(connection)
                display_table(results)

            # Uh oh, problem happened.
            except (Error, OSError, RuntimeError) as error:
                print("\nUnable to communicate with NAS.", flush=True)
                print(f"Error: {error}", flush=True)

            # Make sure that connection done gets closed.
            finally:
                if connection is not None and connection.is_connected():
                    connection.close()

            # Wait for poll_interval seconds before running again.
            time.sleep(poll_interval)

    # If User presses Ctrl + C, stop the process.
    except KeyboardInterrupt:
        print("\n Shutting down Monitoring System...", flush=True)

if __name__ == "__main__":
    main()
