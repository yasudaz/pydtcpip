#!/usr/bin/env python3
"""Export simplified recording metadata (ID, date, duration, channel, genre, title, summary, details) to JSON."""

import argparse
import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Any

import aiohttp
from pydtcpip.dlna.client import DLNAClient, MediaServer
from pydtcpip.dlna.extensions.sony import SonyExtension
from pydtcpip.models import Recording


logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger('export_recordings')


def resolve_server_url(server_arg: str, server_json_path: Path = Path('server.json')) -> str:
    """
    Resolve server argument to a full description URL.
    Supports full URLs, IP addresses, or server names listed in server.json.

    Args:
        server_arg: URL, IP address, or server name
        server_json_path: Path to server.json

    Returns:
        Full device description URL
    """
    if server_arg.startswith('http://') or server_arg.startswith('https://'):
        return server_arg

    # Try resolving from server.json
    if server_json_path.is_file():
        try:
            data = json.loads(server_json_path.read_text(encoding='utf-8'))
            servers = data if isinstance(data, list) else data.get('servers', [])
            for s in servers:
                if not isinstance(s, dict):
                    continue
                name = str(s.get('name', '')).lower()
                ip = str(s.get('ip_address', ''))
                url = str(s.get('url', ''))
                arg_lower = server_arg.lower()
                if (arg_lower in name or server_arg == ip) and url:
                    logger.info(f"Resolved server '{server_arg}' to {url} ({s.get('name')})")
                    return url
        except Exception as ex:
            logger.debug(f'Could not parse {server_json_path}: {ex}')

    # Fall back to assuming it's a hostname or IP address
    return f'http://{server_arg}/'


async def get_all_recordings(server: MediaServer, limit: int | None = None) -> list[Recording]:
    """
    Retrieve all recordings from the server, optimizing container discovery where possible.

    Args:
        server: MediaServer instance
        limit: Optional maximum number of recordings to collect

    Returns:
        List of Recording objects
    """
    recordings: list[Recording] = []
    seen_ids: set[str] = set()

    # Select optimized recording container based on device family profile:
    # - nasne (Sony / Buffalo): '0/video/all'
    # - Sony BDZ / PC TV Plus: 'AllVideos'
    # - Panasonic: 'AV_ALL'
    if server.profile.name == 'nasne':
        candidate_containers = ['0/video/all']
    elif server.profile.name in ('sony_bdz', 'sony_pctv'):
        candidate_containers = ['AllVideos']
    elif server.profile.name == 'panasonic':
        candidate_containers = ['AV_ALL']
    else:
        candidate_containers = ['0/video/all', 'AllVideos', 'AV_ALL']
    target_container: str | None = None

    def is_valid_recording(obj: Recording) -> bool:
        ident = obj.reference_id or obj.id
        # For nasne, strictly include only 0/video/all/* recordings and ignore live tuner channels
        if server.profile.name == 'nasne':
            if not ident.startswith('0/video/all/'):
                return False
        # General filter: exclude live tuner and broadcast items
        if 'LiveTuner' in ident or obj.upnp_class.startswith('object.item.videoItem.videoBroadcast'):
            return False
        return True

    for cid in candidate_containers:
        try:
            res = await server.browse(cid, count=1)
            if res.total_matches > 0:
                target_container = cid
                logger.info(f"Using optimized recording container '{cid}' ({res.total_matches} items reported)")
                break
        except Exception:
            continue

    if target_container:
        # Paged fetch from the single container
        start = 0
        batch_size = 100
        while True:
            if limit and len(recordings) >= limit:
                break
            fetch_count = min(batch_size, limit - len(recordings)) if limit else batch_size
            res = await server.browse(target_container, start=start, count=fetch_count)
            if not res.objects:
                break
            for obj in res.objects:
                if isinstance(obj, Recording) and is_valid_recording(obj):
                    ident = obj.reference_id or obj.id
                    if ident not in seen_ids:
                        seen_ids.add(ident)
                        recordings.append(obj)
            start += res.number_returned
            if res.number_returned == 0 or (res.total_matches and start >= res.total_matches):
                break
    else:
        # Fall back to recursive container traversal
        logger.info('Traversing containers recursively...')
        async for rec in server.iter_recordings():
            if not is_valid_recording(rec):
                continue
            ident = rec.reference_id or rec.id
            if ident not in seen_ids:
                seen_ids.add(ident)
                recordings.append(rec)
                if limit and len(recordings) >= limit:
                    break

    return recordings


async def fetch_sony_details(server: MediaServer, rec: Recording) -> dict[str, str | None]:
    """
    Query Sony extension X_GetTitleDetail for summary, detail0, and detail1.

    Args:
        server: MediaServer with SonyExtension
        rec: Recording object

    Returns:
        Dict with summary, detail0, detail1
    """
    details: dict[str, str | None] = {'summary': None, 'detail0': None, 'detail1': None}
    if not isinstance(server.extension, SonyExtension):
        return details

    identifier = rec.reference_id or rec.id
    # Format Sony title ID from numeric identifier (e.g. V_64841 -> 0x000001000000fd49)
    is_usb = identifier.startswith('USBV_')
    match = re.search(r'\d+', identifier)
    if not match:
        return details

    num = int(match.group(0))
    prefix = '0x00000200' if is_usb else '0x00000100'
    title_id = f'{prefix}{num:08x}'

    try:
        dt = await server.extension.get_title_detail(title_id)
        if dt.items:
            item = dt.items[0]
            summary = item.get_value('summary')
            detail0 = item.get_value('detail0')
            detail1 = item.get_value('detail1')
            details['summary'] = summary.strip() if summary and summary.strip() else None
            details['detail0'] = detail0.strip() if detail0 and detail0.strip() else None
            details['detail1'] = detail1.strip() if detail1 and detail1.strip() else None
    except Exception as ex:
        logger.debug(f'Could not retrieve details for {rec.id} ({title_id}): {ex}')

    return details


async def main() -> None:
    parser = argparse.ArgumentParser(description='Fetch recordings info from DLNA/DTCP-IP server and save as JSON.')
    parser.add_argument(
        'server',
        nargs='?',
        default='http://192.168.1.5:64220/description.xml',
        help='Server description URL, IP address, or server name from server.json (default: http://192.168.1.5:64220/description.xml)',
    )
    parser.add_argument(
        '--server',
        '-s',
        dest='server_opt',
        default=None,
        help='Alternative way to specify server URL/name',
    )
    parser.add_argument(
        '--output',
        '-o',
        default='recordings_info.json',
        help='Output JSON file path (default: recordings_info.json)',
    )
    parser.add_argument(
        '--limit',
        '-n',
        type=int,
        default=None,
        help='Limit number of recordings to export (useful for testing)',
    )
    parser.add_argument(
        '--concurrency',
        '-c',
        type=int,
        default=5,
        help='Concurrent detail requests limit (default: 5)',
    )
    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose debug logging',
    )

    args = parser.parse_args()
    if args.verbose:
        logger.setLevel(logging.DEBUG)

    server_target = args.server_opt or args.server
    server_url = resolve_server_url(server_target)

    logger.info(f'Connecting to server: {server_url}')

    connector = aiohttp.TCPConnector(force_close=True)
    async with aiohttp.ClientSession(connector=connector) as session:
        async with DLNAClient(http_session=session) as dlna:
            server = await dlna.get_server(server_url)
        logger.info(f'Connected to: {server.description.friendly_name} (Profile: {server.profile.name})')

        logger.info('Enumerating recordings...')
        recordings = await get_all_recordings(server, limit=args.limit)
        total = len(recordings)
        logger.info(f'Found {total} recordings.')

        is_sony = isinstance(server.extension, SonyExtension)
        sem = asyncio.Semaphore(args.concurrency)
        processed = 0

        async def process_one(rec: Recording) -> dict[str, Any]:
            nonlocal processed
            details = {'summary': None, 'detail0': None, 'detail1': None}
            if is_sony:
                async with sem:
                    details = await fetch_sony_details(server, rec)

            # Fallback for summary if not found in detail query
            summary = (
                details['summary']
                or (rec.description.strip() if rec.description and rec.description.strip() else None)
                or (rec.long_description.strip() if rec.long_description and rec.long_description.strip() else None)
            )

            processed += 1
            if processed % 50 == 0 or processed == total:
                logger.info(f'Processed {processed}/{total} recordings...')

            return {
                'id': rec.id,
                'date': rec.date or rec.scheduled_start_time,
                'duration': rec.duration,
                'channel': rec.channel_name,
                'genre': rec.genres[0] if rec.genres else None,
                'genres': list(rec.genres),
                'title': rec.title,
                'summary': summary,
                'detail0': details['detail0'],
                'detail1': details['detail1'],
            }

        logger.info('Fetching recording details...')
        results = await asyncio.gather(*(process_one(r) for r in recordings))

    output_path = Path(args.output)
    output_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    logger.info(f'Successfully exported {len(results)} recordings to: {output_path.resolve()}')


if __name__ == '__main__':
    asyncio.run(main())
