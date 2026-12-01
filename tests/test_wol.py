"""Unit tests for Wake-on-LAN magic packet creation, server loading, and transmission."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from pydtcpip.errors import WakeOnLANError
from pydtcpip.wol import (
    WakeOnLANServer,
    create_magic_packet,
    format_mac_address,
    get_arp_table,
    load_servers,
    parse_arp_table,
    parse_mac_address,
    save_servers,
    send_magic_packet,
)


def test_parse_mac_address_valid() -> None:
    expected = bytes.fromhex('001cfc2e9f09')
    assert parse_mac_address('00:1c:fc:2e:9f:09') == expected
    assert parse_mac_address('00-1c-fc-2e-9f-09') == expected
    assert parse_mac_address('001cfc2e9f09') == expected
    assert parse_mac_address('00:1C:FC:2E:9F:09') == expected


def test_parse_mac_address_invalid() -> None:
    with pytest.raises(ValueError, match='Invalid MAC address format'):
        parse_mac_address('00:1c:fc:2e:9f')
    with pytest.raises(ValueError, match='Invalid MAC address format'):
        parse_mac_address('invalid_mac_addr')
    with pytest.raises(ValueError, match='Invalid MAC address format'):
        parse_mac_address('00:1c:fc:2e:9f:09:aa')


def test_create_magic_packet() -> None:
    mac = bytes.fromhex('f84e173f5eaf')
    packet = create_magic_packet(mac)
    assert len(packet) == 102
    assert packet[:6] == b'\xff' * 6
    assert packet[6:] == mac * 16


def test_load_servers_list(tmp_path: Path) -> None:
    data = [
        {
            'name': 'Test Server 1',
            'mac_address': '00-1c-fc-2e-9f-09',
            'ip_address': '192.168.1.129',
            'profile': 'nasne',
        },
        {
            'name': 'Test Server 2',
            'mac': 'f8:4e:17:3f:5e:af',
        },
    ]
    file_path = tmp_path / 'servers.json'
    file_path.write_text(json.dumps(data), encoding='utf-8')

    servers = load_servers(file_path)
    assert len(servers) == 2
    assert servers[0].name == 'Test Server 1'
    assert servers[0].mac_address == '00-1c-fc-2e-9f-09'
    assert servers[0].ip_address == '192.168.1.129'
    assert servers[0].profile == 'nasne'
    assert servers[1].name == 'Test Server 2'
    assert servers[1].mac_address == 'f8:4e:17:3f:5e:af'


def test_load_servers_dict(tmp_path: Path) -> None:
    data = {
        'servers': [
            {
                'name': 'Server A',
                'mac_address': '00-11-22-33-44-55',
            }
        ]
    }
    file_path = tmp_path / 'servers_dict.json'
    file_path.write_text(json.dumps(data), encoding='utf-8')

    servers = load_servers(file_path)
    assert len(servers) == 1
    assert servers[0].name == 'Server A'
    assert servers[0].mac_address == '00-11-22-33-44-55'


def test_load_servers_missing_file(tmp_path: Path) -> None:
    with pytest.raises(WakeOnLANError, match='Server list file not found'):
        load_servers(tmp_path / 'non_existent.json')


def test_load_servers_invalid_json(tmp_path: Path) -> None:
    file_path = tmp_path / 'invalid.json'
    file_path.write_text('{invalid json', encoding='utf-8')
    with pytest.raises(WakeOnLANError, match='Could not read server list file'):
        load_servers(file_path)


def test_load_servers_empty_or_no_mac(tmp_path: Path) -> None:
    file_path = tmp_path / 'empty.json'
    file_path.write_text(json.dumps([{'name': 'No MAC'}]), encoding='utf-8')
    with pytest.raises(WakeOnLANError, match='No valid servers with MAC addresses found'):
        load_servers(file_path)


def test_send_magic_packet() -> None:
    with (
        patch('socket.socket') as mock_socket_class,
        patch('pydtcpip.wol._local_ipv4_interfaces', return_value=['192.168.1.50']),
    ):
        mock_sock = MagicMock()
        mock_socket_class.return_value.__enter__.return_value = mock_sock

        send_magic_packet('00:1c:fc:2e:9f:09', broadcast_address='192.168.1.255', port=9)

        assert mock_sock.sendto.called
        call_args = mock_sock.sendto.call_args[0]
        assert call_args[0] == create_magic_packet(bytes.fromhex('001cfc2e9f09'))
        assert call_args[1] == ('192.168.1.255', 9)


def test_format_mac_address() -> None:
    assert format_mac_address('00:1C:FC:2E:9F:09') == '00-1c-fc-2e-9f-09'
    assert format_mac_address('001cfc2e9f09') == '00-1c-fc-2e-9f-09'


def test_parse_arp_table_windows_and_unix() -> None:
    windows_output = """
Interface: 192.168.1.22 --- 0xe
  Internet Address      Physical Address      Type
  192.168.1.129         00-1c-fc-2e-9f-09     dynamic
  192.168.1.255         ff-ff-ff-ff-ff-ff     static
  224.0.0.22            01-00-5e-00-00-16     static
"""
    assert parse_arp_table(windows_output) == {'192.168.1.129': '00-1c-fc-2e-9f-09'}

    unix_output = """
? (192.168.1.11) at f8:4e:17:3f:5e:af [ether] on eth0
? (192.168.1.5) at 54:53:ed:8d:f1:86 on en0 ifscope [ethernet]
? (192.168.1.10) at 0:d4:3c:f9:49:8 on en0 ifscope [ethernet]
"""
    assert parse_arp_table(unix_output) == {
        '192.168.1.11': 'f8-4e-17-3f-5e-af',
        '192.168.1.5': '54-53-ed-8d-f1-86',
        '192.168.1.10': '00-d4-3c-f9-49-08',
    }


def test_get_arp_table_handles_error() -> None:
    with patch('subprocess.run', side_effect=OSError('arp not found')):
        assert get_arp_table() == {}


def test_save_servers_create_and_merge(tmp_path: Path) -> None:
    file_path = tmp_path / 'server.json'
    initial = [
        WakeOnLANServer(
            name='nasne old',
            url='http://192.168.1.129:58888/',
            profile='nasne',
            mac_address='00-1c-fc-2e-9f-09',
            ip_address='192.168.1.129',
            manufacturer='Sony Computer Entertainment Inc.',
            model='nasne',
        ),
        WakeOnLANServer(
            name='BDZ-AT970T',
            url='http://192.168.1.5:64220/description.xml',
            profile='sony_bdz (unverified)',
            mac_address='54-53-ed-8d-f1-86',
            ip_address='192.168.1.5',
            manufacturer='Sony Corporation',
            model='Sony-BDZ',
        ),
    ]
    saved = save_servers(file_path, initial)
    assert len(saved) == 2

    # Merge update: nasne found without MAC (preserves existing MAC), new server added, offline BDZ-AT970T kept
    updated_batch = [
        WakeOnLANServer(
            name='nasne old',
            url='http://192.168.1.129:58888/',
            profile='nasne',
            mac_address='',
            ip_address='192.168.1.129',
            manufacturer='Sony Computer Entertainment Inc.',
            model='nasne',
        ),
        WakeOnLANServer(
            name='BDR - BDZ-FBT2200',
            url='http://192.168.1.11:64220/description.xml',
            profile='sony_bdz (unverified)',
            mac_address='f8-4e-17-3f-5e-af',
            ip_address='192.168.1.11',
            manufacturer='Sony Corporation',
            model='Sony-BDZ',
        ),
    ]
    merged = save_servers(file_path, updated_batch, merge=True)
    assert [s.name for s in merged] == ['nasne old', 'BDZ-AT970T', 'BDR - BDZ-FBT2200']
    assert merged[0].mac_address == '00-1c-fc-2e-9f-09'

    # Overwrite without merge
    overwritten = save_servers(file_path, updated_batch[1:], merge=False)
    assert [s.name for s in overwritten] == ['BDR - BDZ-FBT2200']
    loaded = load_servers(file_path)
    assert len(loaded) == 1
    assert loaded[0].mac_address == 'f8-4e-17-3f-5e-af'
