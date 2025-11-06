import sys
import json
import math

def ipv4_to_value(ipv4_addr):
    """
    ipv4_addr: "255.255.0.0"
    return:    4294901760  (Which is 0xffff0000 hex)
    """
    ip_addr_arr = ipv4_addr.split(".")
    ip_addr_arr = list(map(int, ip_addr_arr))
    cond_ip = (ip_addr_arr[0] << 24) | (ip_addr_arr[1] << 16) | (ip_addr_arr[2] << 8) | ip_addr_arr[3]
    return cond_ip

def value_to_ipv4(addr):
    """
    addr:   0xffff0000 0b11111111111111110000000000000000 4294901760
    return: "255.255.0.0"
    """
    first_octet = (addr >> 24) & 0xff # last byte
    second_octet = (addr >> 16) & 0xff
    third_octet = (addr >> 8) & 0xff
    fourth_octet = (addr) & 0xff

    ip_addr = f"{first_octet:x}.{second_octet:x}.{third_octet:x}.{fourth_octet:x}"

    return ip_addr

def get_subnet_mask_value(slash):
    """
    slash:  "/16"
    return: 0xffff0000 0b11111111111111110000000000000000 4294901760

    slash:  "10.20.30.40/23"
    return: 0xfffffe00 0b11111111111111111111111000000000 4294966784
    """
    net_bits = int(slash.split("/")[1])
    run_of_ones = ( 1 << net_bits ) - 1 # runs of net_bits ones
    mask = run_of_ones << (32 - net_bits)
    return mask

def ips_same_subnet(ip1, ip2, slash):
    """
    ip1:    "10.23.121.17"
    ip2:    "10.23.121.225"
    slash:  "/23"
    return: True
    
    ip1:    "10.23.230.22"
    ip2:    "10.24.121.225"
    slash:  "/16"
    return: False
    """
    ip1_cond = ipv4_to_value(ip1) # condensed IP
    ip2_cond = ipv4_to_value(ip2)
    mask = get_subnet_mask_value(slash)

    net_id1 = ip1_cond & mask
    net_id2 = ip2_cond & mask

    return net_id1 == net_id2

def find_router_for_ip(routers, ip):
    """
    routers: {
        "1.2.3.1": {
            "netmask": "/"
        },
        "1.2.4.1": {
            "netmask": "/24"
        }
        ...
    }
    ip: "1.2.3.5"
    return: "1.2.3.1"
    """
    for router_ip, details in routers.items():
        netmask = details["netmask"]
        if ips_same_subnet(router_ip, ip, netmask) :
            return router_ip
        
    return None

def find_smallest(distance, to_visit) :
    min_dist = math.inf
    min_dist_router = None
    for router_ip in to_visit:
        dist = distance[router_ip]
        if(dist < min_dist ) :
            min_dist = dist
            min_dist_router = router_ip

    return min_dist_router

def dijkstras_shortest_path(routers, src_ip, dest_ip):
    """
    {
        "10.34.98.1": {
            "connections": {
                "10.34.166.1": {
                    "netmask": "/24",
                    "interface": "en0",
                    "ad": 70
                },
                "10.34.194.1": {
                    "netmask": "/24",
                    "interface": "en1",
                    "ad": 93
                },
                "10.34.46.1": {
                    "netmask": "/24",
                    "interface": "en2",
                    "ad": 64
                }
            },
            "netmask": "/24",
            "if_count": 3,
            "if_prefix": "en"
        },
        ...
    """

    to_visit = set()
    distance = {}
    parent = {}

    for router_ip, router_info in routers.items() :
        distance[router_ip] = math.inf
        parent[router_ip] = None
        to_visit.add(router_ip)

    src_router = find_router_for_ip(routers, src_ip)
    dest_router = find_router_for_ip(routers, dest_ip)

    if(src_router == dest_router) :
        return []
    
    distance[src_router] = 0

    while(to_visit) :
        # vertex in to_visit with min distance
        curr_router = find_smallest(distance, to_visit)

        to_visit.remove(curr_router)

        # for each neighbor of curr_router still in to_visit
        for neigbour in routers[curr_router]["connections"] :
            if neigbour in to_visit :

                # alt ← distance[curr_router] + Graph.Edges(curr_router, neigbour)
                ad = routers[curr_router]["connections"][neigbour]["ad"]
                alt = distance[curr_router] + ad

                if(alt < distance[neigbour]) :
                    distance[neigbour] = alt
                    parent[neigbour] = curr_router

    # construct path from the tree
    curr_router = dest_router
    path = []
    while(curr_router != src_router) :
        path.append(curr_router)
        curr_router = parent[curr_router]
    path.append(curr_router)
    path.reverse()

    return path
    


def read_routers(file_name):
    with open(file_name) as fp:
        data = fp.read()

    return json.loads(data)

def find_routes(routers, src_dest_pairs):
    for src_ip, dest_ip in src_dest_pairs:
        path = dijkstras_shortest_path(routers, src_ip, dest_ip)
        print(f"{src_ip:>15s} -> {dest_ip:<15s}  {repr(path)}")

def usage():
    print("usage: dijkstra.py infile.json", file=sys.stderr)

def main(argv):
    try:
        router_file_name = argv[1]
    except:
        usage()
        return 1

    json_data = read_routers(router_file_name)

    routers = json_data["routers"]
    routes = json_data["src-dest"]

    find_routes(routers, routes)

if __name__ == "__main__":
    sys.exit(main(sys.argv))