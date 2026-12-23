# Adapted; source and license in ../CREDITS.md
def _get_local_ray_node_slots(num_cpus: int, num_gpus: int, num_cpus_per_node: int, num_gpus_per_node: int):
    if num_cpus_per_node > num_cpus:
        raise ValueError(f'cpu number per Ray worker node should be <= spark worker node CPU cores, you set cpu number per Ray worker node to {num_cpus_per_node} but spark worker node CPU core number is {num_cpus}.')
    num_ray_node_slots = num_cpus // num_cpus_per_node
    if num_gpus_per_node > 0:
        if num_gpus_per_node > num_gpus:
            raise ValueError(f'gpu number per Ray worker node should be <= spark worker node GPU number, you set GPU devices number per Ray worker node to {num_gpus_per_node} but spark worker node GPU devices number is {num_gpus}.')
        if num_ray_node_slots > num_gpus // num_gpus_per_node:
            num_ray_node_slots = num_gpus // num_gpus_per_node
    return num_ray_node_slots
