"""Wake-on-LAN magic packet generation and sending for network devices."""

import json
import logging
import re
import socket
import subprocess
from collections.abc import Sequence
from ipaddress import IPv4Address
from pathlib import Path

import ifaddr
from pydantic import BaseModel, Field

from pydtcpip.errors import WakeOnLANError


_LOGGER = logging.getLogger('pydtcpip')


def _local_ipv4_interfaces() -> list[str]:
    """
    Enumerate non-loopback local IPv4 addresses.

    Returns:
        list[str]: Configured non-loopback IPv4 addresses
    """

    return sorted(
        {
            address.ip
            for adapter in ifaddr.get_adapters()
            for address in adapter.ips
            if isinstance(address.ip, str)
            and IPv4Address(address.ip).is_loopback is False
            and IPv4Address(address.ip).is_unspecified is False
            and IPv4Address(address.ip).is_link_local is False
        }
    )


class WakeOnLANServer(BaseModel):
    """Server entry in a server list file."""

    name: str = Field(description='Server display name')
    mac_address: str = Field(description='Hardware MAC address')
    url: str | None = Field(default=None, description='Device description URL')
    profile: str | None = Field(default=None, description='DLNA profile name')
    mac_address: str = Field(default='', description='Hardware MAC address')
    ip_address: str | None = Field(default=None, description='IP address of the server')
    manufacturer: str | None = Field(default=None, description='Manufacturer name')
    model: str | None = Field(default=None, description='Model name')


def format_mac_address(mac_address: str) -> str:
    """
    Normalize a MAC address string to lowercase hyphen-separated format.

    Args:
        mac_address (str): MAC address in any supported format

    Returns:
        str: Normalized MAC address (e.g., '00-1c-fc-2e-9f-09')
    """

    raw = parse_mac_address(mac_address)
    return '-'.join(f'{byte:02x}' for byte in raw)


_ARP_LINE_PATTERN = re.compile(
    r'(?P<ip>\d{1,3}(?:\.\d{1,3}){3})\s+(?:at\s+)?(?P<mac>(?:[0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2})',
)


def parse_arp_table(output: str) -> dict[str, str]:
    """
    Parse the output of `arp -a` into an IP-to-MAC mapping.

    Args:
        output (str): Raw text output from `arp -a`

    Returns:
        dict[str, str]: Mapping of IPv4 address to normalized lowercase hyphen-separated MAC address
    """

    mapping: dict[str, str] = {}
    for line in output.splitlines():
        # Strip optional parentheses around IP on macOS/Linux (e.g. '? (192.168.1.1) at ...')
        normalized_line = line.replace('(', ' ').replace(')', ' ')
        match = _ARP_LINE_PATTERN.search(normalized_line)
        if match is None:
            continue
        ip = match.group('ip')
        raw_mac = match.group('mac')
        # Pad single-digit octets (macOS `arp -a` may omit leading zeros, e.g. '0:1c:fc:...')
        octets = re.split(r'[:-]', raw_mac)
        padded_mac = ''.join(octet.zfill(2) for octet in octets)
        try:
            formatted = format_mac_address(padded_mac)
        except ValueError:
            continue
        # Ignore broadcast and IPv4 multicast MAC addresses
        if formatted == 'ff-ff-ff-ff-ff-ff' or formatted.startswith('01-00-5e-'):
            continue
        mapping[ip] = formatted
    return mapping


def get_arp_table() -> dict[str, str]:
    """
    Execute `arp -a` and return an IPv4-to-MAC address mapping.

    Returns:
        dict[str, str]: Mapping of IPv4 address to normalized MAC address
    """

    try:
        completed = subprocess.run(
            ['arp', '-a'],
            capture_output=True,
            check=False,
            timeout=5.0,
        )
    except (OSError, subprocess.SubprocessError) as ex:
        _LOGGER.debug(f'Failed to run arp -a: {ex}')
        return {}

    if completed.returncode != 0:
        _LOGGER.debug(f'arp -a exited with status {completed.returncode}')
        return {}

    raw_bytes = completed.stdout
    for encoding in ('utf-8', 'cp932', 'latin-1'):
        try:
            text = raw_bytes.decode(encoding)
            return parse_arp_table(text)
        except UnicodeDecodeError:
            continue
    return {}


def parse_mac_address(mac_address: str) -> bytes:
    """
    Parse a MAC address string into 6 raw bytes.

    Args:
        mac_address (str): MAC address separated by colons, hyphens, or unseparated hex

    Returns:
        bytes: 6-byte raw hardware MAC address

    Raises:
        ValueError: If the MAC address string is invalid
    """

    cleaned = re.sub(r'[^0-9a-fA-F]', '', mac_address)
    if len(cleaned) != 12:
        raise ValueError(f'Invalid MAC address format: {mac_address!r} (expected 12 hexadecimal characters)')
    return bytes.fromhex(cleaned)


def create_magic_packet(mac: bytes) -> bytes:
    """
    Create a Wake-on-LAN magic packet payload.

    Args:
        mac (bytes): 6-byte MAC address

    Returns:
        bytes: 102-byte magic packet (6 bytes of 0xFF followed by 16 repetitions of MAC)
    """

    if len(mac) != 6:
        raise ValueError(f'MAC address must be exactly 6 bytes, got {len(mac)}')
    return b'\xff' * 6 + mac * 16


def send_magic_packet(
    mac_address: str,
    *,
    broadcast_address: str = '255.255.255.255',
    port: int = 9,
) -> None:
    """
    Send a Wake-on-LAN magic packet over UDP broadcast.

    Args:
        mac_address (str): Target MAC address
        broadcast_address (str): Broadcast IPv4 destination address (defaults to 255.255.255.255)
        port (int): UDP destination port (defaults to 9)
    """

    mac = parse_mac_address(mac_address)
    packet = create_magic_packet(mac)

    # Broadcast on 255.255.255.255 and across all active local network interfaces
    interfaces = _local_ipv4_interfaces()

    # Always attempt the primary broadcast socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            sock.sendto(packet, (broadcast_address, port))
        except OSError as ex:
            _LOGGER.debug(f'Failed to broadcast magic packet to {broadcast_address}:{port}: {ex}')

    # Also send from each local interface to ensure multi-homed networks receive it
    for iface in interfaces:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as iface_sock:
                iface_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                iface_sock.bind((iface, 0))
                iface_sock.sendto(packet, (broadcast_address, port))
        except OSError as ex:
            _LOGGER.debug(f'Could not send WOL magic packet through interface {iface}: {ex}')


def load_servers(path: Path) -> list[WakeOnLANServer]:
def _read_server_entries(path: Path, *, require_mac: bool) -> list[WakeOnLANServer]:
    """
    Load a list of servers from a JSON file.
    Read and parse server entries from a JSON file.

    Args:
        path (Path): Path to the JSON file
        require_mac (bool): Skip entries without a MAC address when True

    Returns:
        list[WakeOnLANServer]: Parsed list of server entries
        list[WakeOnLANServer]: Parsed server entries

    Raises:
        WakeOnLANError: If the file does not exist, is invalid JSON, or lacks required fields
        WakeOnLANError: If the file cannot be read or has an unexpected format
    """

    if path.is_file() is False:
        raise WakeOnLANError(f'Server list file not found: {path}')

    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (json.JSONDecodeError, OSError) as ex:
        raise WakeOnLANError(f'Could not read server list file {path}: {ex}') from ex

    raw_list: list[object] = []
    if isinstance(data, list):
        raw_list = data
    elif isinstance(data, dict):
        if 'servers' in data and isinstance(data['servers'], list):
            raw_list = data['servers']
        else:
            for key, val in data.items():
                if isinstance(val, dict):
                    entry = dict(val)
                    entry.setdefault('name', key)
                    raw_list.append(entry)
    else:
        raise WakeOnLANError(f'Unexpected format in {path}: expected a JSON list or object')

    servers: list[WakeOnLANServer] = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        name = str(item.get('name') or item.get('server_name') or 'Unnamed server')
        mac = str(item.get('mac_address') or item.get('mac') or item.get('physical_address') or '')
        if not mac:
        if require_mac and not mac:
            continue
        servers.append(
            WakeOnLANServer(
                name=name,
                mac_address=mac,
                url=str(item['url']) if item.get('url') else None,
                profile=str(item['profile']) if item.get('profile') else None,
                ip_address=str(item['ip_address'] or item.get('ip'))
                ip_address=str(item.get('ip_address') or item.get('ip'))
                if (item.get('ip_address') or item.get('ip'))
                else None,
                manufacturer=str(item['manufacturer']) if item.get('manufacturer') else None,
                model=str(item['model']) if item.get('model') else None,
            )
        )
    return servers


def load_servers(path: Path) -> list[WakeOnLANServer]:
    """
    Load a list of servers from a JSON file.

    Args:
        path (Path): Path to the JSON file

    Returns:
        list[WakeOnLANServer]: Parsed list of server entries

    Raises:
        WakeOnLANError: If the file does not exist, is invalid JSON, or lacks required fields
    """

    if path.is_file() is False:
        raise WakeOnLANError(f'Server list file not found: {path}')

    servers = _read_server_entries(path, require_mac=True)
    if not servers:
        raise WakeOnLANError(f'No valid servers with MAC addresses found in {path}')

    return servers


def _find_matching_server_index(existing: list[WakeOnLANServer], candidate: WakeOnLANServer) -> int | None:
    """
    Find the index of an existing server matching a discovered candidate.

    Args:
        existing (list[WakeOnLANServer]): Existing server entries
        candidate (WakeOnLANServer): Newly discovered server entry

    Returns:
        int | None: Matching index, or None if not found
    """

    for index, entry in enumerate(existing):
        if candidate.url and entry.url and candidate.url == entry.url:
            return index
        if candidate.name == entry.name and candidate.ip_address and candidate.ip_address == entry.ip_address:
            return index
    return None


def save_servers(path: Path, servers: Sequence[WakeOnLANServer], *, merge: bool = True) -> list[WakeOnLANServer]:
    """
    Save discovered servers to a JSON file, optionally merging with an existing file.

    Args:
        path (Path): Destination JSON file path
        servers (Sequence[WakeOnLANServer]): Discovered server entries to write
        merge (bool): Preserve and update existing entries when the file already exists

    Returns:
        list[WakeOnLANServer]: Final list of server entries written to disk

    Raises:
        WakeOnLANError: If writing the file fails
    """

    result: list[WakeOnLANServer] = []
    if merge and path.is_file():
        try:
            result = _read_server_entries(path, require_mac=False)
        except WakeOnLANError as ex:
            _LOGGER.warning(f'Could not merge existing server list {path}, overwriting: {ex}')
            result = []

    for server in servers:
        match_index = _find_matching_server_index(result, server)
        if match_index is None:
            result.append(server)
        else:
            previous = result[match_index]
            result[match_index] = server.model_copy(
                update={
                    'mac_address': server.mac_address or previous.mac_address,
                }
            )

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = [entry.model_dump() for entry in result]
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    except OSError as ex:
        raise WakeOnLANError(f'Could not write server list file {path}: {ex}') from ex

    return result
