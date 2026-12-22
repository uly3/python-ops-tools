import sys, argparse, ipaddress

start_parse = argparse.ArgumentParser(description="Give it a CIDR and it tells you the network, broadcast address, usable range and host count.")

start_parse.add_argument("cidr", type=str, help="Input an IPv4 Address in CIDR notation (EX: 10.0.1.0/24)")
start_parse.add_argument("--contains", type=str, help="Check if this IPv4 Address is within the range of the positional IPv4 Address")
start_parse.add_argument("--azure", action="store_true", help="Apply Azure's IPv4 range rule")

parser = start_parse.parse_args()

Network = None
Netmask = None
Broadcast = None
First_Host = None
Last_Host = None
Usable = None
Type = None

try:
    IP4_address_network = ipaddress.ip_network(parser.cidr)

    if IP4_address_network.version == 6:
        print(f"NOT A IPV4 NETWORK! Must be IPv4 Address Network: {IP4_address_network}", file=sys.stderr)
        sys.exit(1)

    if IP4_address_network.prefixlen == 31:
        Network = IP4_address_network
        Netmask = IP4_address_network.netmask
        Broadcast = "none (point-to-point link)"
        First_Host = IP4_address_network.network_address
        Last_Host = IP4_address_network.broadcast_address
        Usable = 2
        Type = "Private" if IP4_address_network.is_private else "Public"

    elif IP4_address_network.prefixlen == 32:
        Network = IP4_address_network
        Netmask = IP4_address_network.netmask
        Broadcast = "none (single host)"
        First_Host = IP4_address_network.network_address
        Last_Host = IP4_address_network.network_address
        Usable = 1
        Type = "Private" if IP4_address_network.is_private else "Public"

    else:
        Network = IP4_address_network
        Netmask = IP4_address_network.netmask
        Broadcast = IP4_address_network.broadcast_address
        First_Host = IP4_address_network.network_address + 1
        Last_Host = IP4_address_network.broadcast_address - 1
        Usable = IP4_address_network.num_addresses - 2
        Type = "Private" if IP4_address_network.is_private else "Public"

    print(f"Network: {Network}")
    print(f"Netmask: {Netmask}")
    print(f"Broadcast: {Broadcast}")
    print(f"First Host: {First_Host}")
    print(f"Last Host: {Last_Host}")
    print(f"Usable: {Usable}")
    print(f"Type: {Type}")

    if parser.azure:
        if IP4_address_network.prefixlen <= 29:
            print(f"Azure Network:\n")

            print(f"Network: {Network}")
            print(f"Gateway: {First_Host}")
            print(f"First DNS: {First_Host + 1}")
            print(f"Second DNS: {First_Host + 2}")
            print(f"First Usable: {First_Host + 3}")
            print(f"Last Usable: {Last_Host}")
            print(f"Broadcast: {Broadcast}")
            print(f"Usable: {IP4_address_network.num_addresses - 5}")
            print(f"Type: {Type}")
        else:
            print(f"Network is too small for Azure... Prefix Length: /{IP4_address_network.prefixlen}", file=sys.stderr)
            sys.exit(1)
    if parser.contains:
        try:
            ipv4 = ipaddress.IPv4Address(parser.contains)
        except ValueError:
            print(f"INVALID IP... {parser.contains}", file=sys.stderr)
            sys.exit(1)

        flag = True if ipv4 in IP4_address_network else False

        if flag:
             print(f"\nYes, {ipv4} exists within {IP4_address_network} network")
             sys.exit(0)
        else:
            print(f"\nNo, {ipv4} is not within {IP4_address_network} network")
            sys.exit(1)

except ValueError as e:
    print(f"NOT A NETWORK! {e}", file=sys.stderr)
    sys.exit(1)
