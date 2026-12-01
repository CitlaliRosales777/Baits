"""Descubrimiento de solo lectura del HP: nombres mDNS y puertos en vecinos LAN conocidos."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import ipaddress
import json
import socket
import struct
import time

NAMES = ['ubuntu-hp.local', 'fredy-HP-All-in-One-24-df0xxx.local']


def dns_name(data, offset, seen=0):
    if seen > 15:
        raise ValueError('Compresión DNS inválida')
    labels = []
    while True:
        size = data[offset]
        if size & 0xc0 == 0xc0:
            pointer = ((size & 0x3f) << 8) | data[offset + 1]
            name, _ = dns_name(data, pointer, seen + 1)
            labels.append(name)
            return '.'.join(labels), offset + 2
        offset += 1
        if not size:
            return '.'.join(labels), offset
        labels.append(data[offset:offset + size].decode('utf-8', 'replace'))
        offset += size


def mdns(local_ip):
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.bind((local_ip, 0))
        client.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(local_ip))
        client.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        client.settimeout(.5)
        for name in NAMES:
            encoded = b''.join(bytes([len(part)]) + part.encode() for part in name.split('.')) + b'\0'
            # QU solicita respuesta unicast al puerto efímero, sin modificar servicios mDNS.
            packet = struct.pack('!6H', 0, 0, 1, 0, 0, 0) + encoded + struct.pack('!HH', 1, 0x8001)
            client.sendto(packet, ('224.0.0.251', 5353))
        until = time.monotonic() + 4
        while time.monotonic() < until:
            try:
                data, origin = client.recvfrom(8192)
                _, _, questions, answers, authority, additional = struct.unpack_from('!6H', data)
                offset = 12
                for _ in range(questions):
                    _, offset = dns_name(data, offset)
                    offset += 4
                for _ in range(answers + authority + additional):
                    name, offset = dns_name(data, offset)
                    kind, _, _, length = struct.unpack_from('!HHIH', data, offset)
                    offset += 10
                    if kind == 1 and length == 4 and name.lower() in [n.lower() for n in NAMES]:
                        row = {'name': name, 'address': socket.inet_ntoa(data[offset:offset + 4]), 'responder': origin[0]}
                        if row not in found:
                            found.append(row)
                    offset += length
            except socket.timeout:
                continue
            except (ValueError, IndexError, struct.error):
                continue
    return found


def probe(item):
    address, port = item
    row = {'address': address, 'port': port, 'open': False}
    try:
        with socket.create_connection((address, port), timeout=2) as client:
            row['open'] = True
            client.settimeout(1)
            if port == 22:
                row['banner'] = client.recv(256).decode('ascii', 'replace').strip()
            elif port == 3306:
                data = client.recv(256)
                row['version'] = data[5:].split(b'\0')[0].decode('ascii', 'replace')
    except (OSError, TimeoutError) as error:
        row['error'] = type(error).__name__
    return row


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local-ip', required=True)
    parser.add_argument('--prefix-length', type=int, default=24)
    parser.add_argument('--neighbor', action='append', default=[])
    parser.add_argument('--scan-ssh', action='store_true')
    args = parser.parse_args()
    network = ipaddress.ip_interface(f'{args.local_ip}/{args.prefix_length}').network
    if not network.is_private or network.num_addresses > 256:
        raise SystemExit('El diagnóstico permite únicamente una subred privada local de hasta 256 direcciones.')
    if any(ipaddress.ip_address(address) not in network for address in args.neighbor):
        raise SystemExit('Los vecinos deben pertenecer a la subred local verificada.')
    matches = [row for row in mdns(args.local_ip) if ipaddress.ip_address(row['address']) in network]
    candidates = sorted({r['address'] for r in matches} | set(args.neighbor) | {'100.112.196.81'})
    with ThreadPoolExecutor(max_workers=8) as pool:
        ports = list(pool.map(probe, [(ip, port) for ip in candidates for port in (22, 3306)]))
    discovery = []
    if args.scan_ssh:
        # Una sola conexión por dirección, a SSH, sin autenticar ni enviar credenciales.
        def ssh_probe(address):
            try:
                with socket.create_connection((str(address), 22), timeout=.7) as client:
                    client.settimeout(.7)
                    return {'address': str(address), 'banner': client.recv(256).decode('ascii', 'replace').strip()}
            except OSError:
                return None
        with ThreadPoolExecutor(max_workers=24) as pool:
            discovery = [row for row in pool.map(ssh_probe, [ip for ip in network.hosts() if str(ip) != args.local_ip]) if row]
    print(json.dumps({'localIP': args.local_ip, 'network': str(network), 'mdns': matches, 'probes': ports, 'sshDiscovery': discovery}, indent=2))
