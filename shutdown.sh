# Remove all instances of each service.
#docker service rm network_interference_mapper_hmi_display
#docker service rm network_interference_mapper_logger
#docker service rm network_interference_mapper_poller

# Dismantle the service stack.
echo "Removing network_interference_mapper stack..."
docker stack rm network_interference_mapper
echo "network_interference_mapper stack removed."

# Dismantle the Device Manager stack.
echo "Removing Device Manager stack..."
docker stack rm device_manager
echo "Device Manager stack removed."

echo "Shutdown complete."
