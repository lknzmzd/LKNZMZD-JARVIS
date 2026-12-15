"""Local-only, discovery-only diagnostic for the owner's PTZ camera.
Run in the existing aiopppp virtual environment on Windows.
No login, video capture, motor commands, or configuration changes.
"""
import argparse
import asyncio
import concurrent.futures
import ipaddress
import logging
import re
import socket
import subprocess
import sys


def ping(host):
    try:
        subprocess.run(['ping', '-n', '1', '-w', '350', str(host)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=4, check=False)
    except (OSError, subprocess.TimeoutExpired):
        pass


def neighbors(network):
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(ping, network.hosts()))
    out = subprocess.check_output(['arp', '-a'], text=True, errors='replace')
    entries = {}
    for ip, mac in re.findall(r'^\s*(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F-]{17})\s+', out, re.M):
        addr = ipaddress.IPv4Address(ip)
        if addr in network and addr not in (network.network_address, network.broadcast_address):
            entries[ip] = mac.lower()
    return entries


async def discover(targets, seconds):
    from aiopppp.discover import Discovery
    found = {}

    def on_found(device):
        name = str(device.dev_id)
        key = (name, device.addr)
        if key not in found:
            found[key] = device
            print(f'PPPP DISCOVERED: {name} at {device.addr}:{device.port}', flush=True)

    async def probe(target):
        d = Discovery(remote_addr=target)
        try:
            await asyncio.wait_for(d.discover(on_found, period=3), timeout=seconds)
        except asyncio.TimeoutError:
            pass
        except Exception as exc:
            print(f'Discovery error on {target}: {type(exc).__name__}: {exc}')

    await asyncio.gather(*(probe(t) for t in targets))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--network', required=True, help='Your own local camera subnet in CIDR notation')
    parser.add_argument('--mac', help='Optional known camera MAC address (kept local)')
    parser.add_argument('--seconds', default=25, type=int, choices=range(5, 61), metavar='5-60')
    args = parser.parse_args()
    try:
        network = ipaddress.IPv4Network(args.network, strict=True)
        private = [ipaddress.IPv4Network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')]
        if not any(network.subnet_of(n) for n in private) or not 24 <= network.prefixlen <= 30:
            raise ValueError('Use your private local IPv4 subnet, /24 through /30.')
    except ValueError as exc:
        parser.error(str(exc))
    expected_mac = args.mac.lower().replace(':', '-') if args.mac else None
    if expected_mac and not re.fullmatch(r'(?:[0-9a-f]{2}-){5}[0-9a-f]{2}', expected_mac):
        parser.error('Invalid MAC address.')
    if sys.platform != 'win32':
        parser.error('This diagnostic uses Windows ping and ARP commands.')
    # UDP connect chooses a local route without transmitting a packet.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect((str(next(network.hosts())), 32108))
            local_ip = ipaddress.IPv4Address(sock.getsockname()[0])
        if local_ip not in network:
            print(f'Wrong network: local route uses {local_ip}, not {network}.')
            return 2
    except OSError as exc:
        print(f'No local route: {exc}')
        return 2
    print(f'Local interface: {local_ip} on {network}', flush=True)
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')
    try:
        entries = neighbors(network)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f'ARP check failed: {exc}')
        entries = {}
    print('\nLocal ARP observations (not proof of live sessions):')
    for ip, mac in sorted(entries.items(), key=lambda e: ipaddress.IPv4Address(e[0])):
        print(f'  {ip:16} {mac}' + ('  <- previous PTZ MAC' if mac == expected_mac else ''))
    matches = [ip for ip, mac in entries.items() if mac == expected_mac]
    if expected_mac and not matches:
        print('Specified camera MAC not found. The camera may be disconnected, have a different MAC, or be hidden by network isolation.')
    targets = [str(network.broadcast_address), *matches]
    print('\nDiscovery targets:', ', '.join(targets), flush=True)
    try:
        found = asyncio.run(discover(targets, args.seconds))
    except ImportError as exc:
        print(f'Cannot import aiopppp: {exc}. Use the existing ptz-env Python.')
        return 2
    print('\nRESULT:')
    if found:
        print('PPPP response received. Confirm device ID matches your camera before attempting authentication.')
        print('No login or video test was performed.')
        return 0
    print('No recognized PPPP discovery reply. This does not establish an authentication failure.')
    print('Check camera Wi-Fi association and hotspot client connectivity before changing firmware or passwords.')
    return 1


if __name__ == '__main__':
    sys.exit(main())
