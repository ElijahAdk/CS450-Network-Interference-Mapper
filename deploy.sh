#!/bin/bash

# Configure this Shell script to terminate immediately if any command returns a non-zero exit status.
set -e

echo "Starting deployment..."

# Collect configuration information from the user and create the associated Docker config file and secrets.
python3 configure.py

# Deploy a service to each node that will grant the Poller services access to their host device's hardware.
echo "Deploying Device Managers..."
docker stack deploy -c device_mapping_manager.yaml device_manager
echo "Device Managers started."

# Deploy the Docker Swarm stack.
echo "Deploying services..."
docker stack deploy -c compose.yaml network_interference_mapper
echo "Deployment completed!"
