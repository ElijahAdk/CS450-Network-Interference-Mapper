# CS450-Network-Interference-Mapper

## Official Project Title: Network Interference Mapper

## Application Category: Environmental Control

## Project Purpose Statement:
Interference can be caused by many different problems, which can make it difficult to pinpoint where the issue lies. The Network Interference Mapper aims to assist Network Engineers with this problem by collecting related data via multiple edge devices. These devices pull data from their connected magnetometers for measuring magnetic interference and from iw scans for measuring interference from other devices. Use of this system will allow for quicker network-related troubleshooting.

## Operational Boundaries:

HMI Pi Role: data display

Sense HAT Pi Role: magnetometer and iw polling; data logging

Remote Storage / Infrastructure Role: NAS Database

Optional Additional Nodes: two other Sense HAT Pis

Out-of-Scope Boundaries: Features we intend to exclude are creating a web-based application and implementing scalability.

## Functional Requirements:

1. The data polling service on each Sense HAT Pi must be containerized.

2. The data logging service on each Sense HAT Pi must be containerized.

3. The data display service on the HMI Pi must be containerized.

4. Docker Swarm (running on the HMI Pi) must assign the correct container images to each Pi: one "Display" service on the HMI Pi, and one "Poller" service and one "Logger" service on each Sense HAT Pi in the Swarm.

5. The HMI Pi must have a TCP client socket connection to the classroom NAS that the Display service will use to request recent sensor data from the classroom NAS.

6. Each Sense HAT Pi must have a TCP client-server pair of sockets used by the Poller service to send data to the Logger service.

7. Each Sense HAT Pi must have a TCP client socket connection to the classroom NAS that the Logger service will use to send data to the classroom NAS.

8. The Poller service on each Sense HAT Pi must record Wi-Fi signal strength data from the output of the "iw" Linux command.

9. The Poller service on each Sense HAT Pi must record magnetic field data from its host Pi's onboard magnetometer.

10. Data collection must occur once every ten seconds.

11. The Logger service on each Sense HAT Pi must push sensor data to its own assigned table in the classroom NAS database.

12. The Display service on the HMI Pi must request data from each Logger's table in the classroom NAS database.

13. After receiving data from all database tables, the Display service must update the HMI Pi's touchscreen UI with the new data before sending the next data request.

14. The Display service on the HMI Pi must update the touchscreen UI with the most recent data received from each Sense HAT Pi.

15. The Display service on the HMI Pi must update the touchscreen UI once every five seconds.

16. Each record in the database on the NAS must contain a timestamp marking when a set of data was recorded.

17. Each record in each Sense HAT Pi's assigned table in the database on the NAS must contain that Sense HAT Pi's reported Wi-Fi signal strength data.

18. Each record in each Sense HAT Pi's assigned table in the database on the NAS must contain that Sense HAT Pi's reported magnetometer data.

## Non-Functional Requirements:

1. Each GitHub commit must be made with a singular purpose and a comment that describes the details and purpose of the commit.

2. Data records must be sent to the NAS and project code must be backed up on the GitHub repository.

3. Docker Swarm requires port number 2337 for cluster management.

4. Docker Swarm requires port number 7946 for node discovery.

5. Docker Swarm requires port number 4789 for VXLAN traffic.

6. The classroom NAS requires port number 3306 for data logging.

7. Each Sense HAT Pi requires port number 41001 for communication between its logger and poller service.

8. A vacant subnet must be explicitly declared for Docker Swarm to use to prevent subnet collision.

9. Traffic, broadcasts, and discovery probes must be restricted to the 192.168.5.0/24 subnet.

10. We will execute ss -tulnp | grep -E ':(2337|7946|4789|3306|41001)\b' during the expo to prove the sockets are operating as designed.

11. We will execute sudo lsof -i :2337 -i :7946 -i :4789 -i :3306 –i :41001 during the expo to prove the processes are operating as designed.

12. We will execute ip -br addr, ping -c 4 192.168.42 on the SenseHat Pis, and sudo ethtool eth0 during the expo to prove the links are operating as designed.

13. We will execute sudo systemctl enable --now docker for automatic startup on system boot and immediate startup in the current session.

14. The system must be able to launch cleanly within 180 seconds of a cold reboot.
