# subnet_calc.py

IPv4 subnet calculator. Give it a CIDR block and it reports the network, netmask, broadcast address, usable host range and host count. It can also check whether an address falls inside the block, and apply Azure's address reservation rule for cloud subnet planning.

Works offline. Standard library only.

## Usage

```bash
python3 subnet_calc.py <cidr> [--contains IP] [--azure]
```

| Argument | Description |
|---|---|
| `cidr` | IPv4 network in CIDR notation, e.g. `10.0.1.0/24` |
| `--contains IP` | Report whether this address is inside the network |
| `--azure` | Also show the subnet as Azure would allocate it |

## Examples

```bash
$ python3 subnet_calc.py 10.0.1.0/24
Network: 10.0.1.0/24
Netmask: 255.255.255.0
Broadcast: 10.0.1.255
First Host: 10.0.1.1
Last Host: 10.0.1.254
Usable: 254
Type: Private
```

Check membership — the exit code is the answer:

```bash
$ python3 subnet_calc.py 10.0.1.0/24 --contains 10.0.99.20
...
No, 10.0.99.20 is not within 10.0.1.0/24 network
$ echo $?
1
```

Plan an Azure subnet:

```bash
$ python3 subnet_calc.py 10.0.1.0/27 --azure
...
Azure Network:

Network: 10.0.1.0/27
Gateway: 10.0.1.1
First DNS: 10.0.1.2
Second DNS: 10.0.1.3
First Usable: 10.0.1.4
Last Usable: 10.0.1.30
Broadcast: 10.0.1.31
Usable: 27
Type: Private
```

## Azure's reservation rule

Azure reserves five addresses in every subnet: the first four and the last one.

```
               .0    .1    .2    .3    .4   …   .30   .31
standard:     net   ├─────────── usable: 30 ────────┤  bcast
azure:        net   gw    dns   dns   ├─ usable: 27 ┤  bcast
```

| Address | Reserved for |
|---|---|
| First | Network address |
| Second | Default gateway |
| Third and fourth | Mapping Azure DNS into the virtual network |
| Last | Broadcast address |

So the first address you can assign to a resource is the network address plus four. The smallest subnet Azure accepts is a /29, which leaves three usable addresses; anything smaller is rejected.

Reference: [Azure Virtual Network FAQ](https://learn.microsoft.com/azure/virtual-network/virtual-networks-faq)

## Edge cases

**/31** — a point-to-point link (RFC 3021). Both addresses are usable hosts, and there is no network or broadcast address.

**/32** — a single host. One usable address, no broadcast.

The usual "network + 1 to broadcast − 1" arithmetic gives nonsense for both, so they're handled separately.

## Why a /8 is instant

The usable range and count are calculated, not enumerated. Listing every host in a /8 means building 16.7 million address objects first — several seconds and a lot of memory — whereas the first host, last host and count are each one subtraction.

## Input handling

| Input | Result |
|---|---|
| Prefix above 32, or an octet above 255 | Rejected with the reason |
| IPv6 network | Rejected — IPv4 only, since IPv6 has no broadcast address |
| Address with host bits set, such as `10.0.1.100/24` | Rejected — give the network address, `10.0.1.0/24` |
| Invalid address for `--contains` | Rejected |

Errors go to stderr as a single line, never a traceback.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Calculated successfully, or the `--contains` address is inside the network |
| `1` | The `--contains` address is outside the network, invalid input, IPv6, or too small for Azure |
| `2` | Invalid arguments |

Usable as a check in a script:

```bash
python3 subnet_calc.py 10.0.1.0/24 --contains "$NEW_HOST_IP" > /dev/null || echo "address is outside the subnet"
```
