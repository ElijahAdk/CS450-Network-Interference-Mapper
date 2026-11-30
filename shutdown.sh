# Remove all instances of each service.
docker service rm network_interference_mapper_hmi_display
docker service rm network_interference_mapper_logger
docker service rm network_interference_mapper_poller

# Dismantle the stack.
docker stack rm network_interference_mapper
