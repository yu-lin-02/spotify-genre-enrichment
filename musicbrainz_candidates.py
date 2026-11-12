"""Find artist genre evidence in MusicBrainz using known recording credits."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from enrich import EVIDENCE_FIELDS, load_csv


BASE = 'https://musicbrainz.org'
USER_AGENT = 'SpotifyGenreEnrichment/1.0 (https://github.com/yu-lin-02)'
FIELDS = EVIDENCE_FIELDS + ['method']
INTERVAL = 1.25
last_call = 0


def fetch(path, **params):
    global last_call
    url = BASE + '/ws/2/' + path + '?' + urlencode(params)
    for attempt in range(3):
        time.sleep(max(0, last_call + INTERVAL - time.monotonic()))
        last_call = time.monotonic()
        try:
            with urlopen(Request(url, headers={'User-Agent': USER_AGENT}), timeout=18) as response:
                return response.read().decode('utf-8')
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            retry_after = error.headers.get('Retry-After', '')
            time.sleep(int(retry_after) if retry_after.isdigit() else 5 * 2 ** attempt)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def normal(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().replace('’', "'").split())


def base_title(title):
    return re.sub(r'\s*[\(\[]\s*(?:feat\.?|with)\s+[^\)\]]+[\)\]]\s*$', '', title, flags=re.I).strip()


def phrase(value):
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def batch_research(batch, whitelist):
    search = {}
    for row in batch:
        original_titles = json.loads(row['example_tracks_json'])
        search[row['artist_name']] = [(base_title(title), title) for title in original_titles if base_title(title)]
    expressions = []
    for name, titles in search.items():
        if titles:
            track_terms = ' OR '.join('recording:' + phrase(t) for t, _ in titles[:2])
            expressions.append(f'(artistname:{phrase(name)} AND ({track_terms}))')
    recordings = []
    if expressions:
        response = json.loads(fetch('recording/', query=' OR '.join(expressions), fmt='json', limit=100))
        recordings = response.get('recordings', [])
    matches = defaultdict(lambda: defaultdict(dict))
    names = defaultdict(list)
    for name in search:
        names[normal(name)].append(name)
    for record in recordings:
        rec_title = normal(base_title(record['title']))
        for credit in record.get('artist-credit', []):
            artist = credit['artist']
            for name in names[normal(artist['name'])]:
                for base, original in search[name]:
                    if rec_title == normal(base):
                        matches[name][artist['id']][original] = record['id']
    ids = {next(iter(by_id)) for by_id in matches.values() if len(by_id) == 1}
    artists = {}
    if ids:
        response = json.loads(fetch('artist/', query=' OR '.join('arid:' + i for i in sorted(ids)), fmt='json', limit=len(ids)))
        artists = {item['id']: item for item in response.get('artists', [])}
    results = []
    for row in batch:
        name = row['artist_name']
        item = dict.fromkeys(FIELDS, '')
        item.update(artist_key=row['artist_key'], artist_name=name, status='unresolved', method='musicbrainz_catalog')
        by_id = matches[name]
        if len(by_id) != 1:
            item['evidence'] = ('MusicBrainz returned more than one artist ID with an exact name and recording match.'
                                if by_id else 'No exact MusicBrainz recording and artist credit match in the catalog search.')
        else:
            artist_id, titles = next(iter(by_id.items()))
            source = BASE + '/artist/' + artist_id
            artist = artists.get(artist_id, {})
            tags = [tag for tag in artist.get('tags', []) if tag['count'] > 0 and tag['name'] in whitelist]
            item['source_url'] = source
            if tags:
                genres = [tag['name'] for tag in sorted(tags, key=lambda tag: (-tag['count'], tag['name']))[:5]]
                records = ', '.join(BASE + '/recording/' + rid for rid in sorted(set(titles.values())))
                item.update(status='supported', genres_json=json.dumps(genres, ensure_ascii=False),
                            matched_tracks_json=json.dumps(sorted(titles), ensure_ascii=False),
                            evidence=f'MusicBrainz artist genre votes and exact artist/recording match. Recording evidence: {records}')
            else:
                item['evidence'] = 'Matching MusicBrainz artist has no positive artist tags from the MusicBrainz genre list.'
        results.append(item)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queue', type=Path, required=True, help='Member 3 queue from enrich.py')
    parser.add_argument('--output', type=Path, required=True, help='Candidate CSV to create or resume')
    parser.add_argument('--exclude-evidence', type=Path, action='append', default=[],
                        help='Evidence CSV whose supported artists are already covered. Repeat as needed.')
    args = parser.parse_args()
    _, queue = load_csv(args.queue, {'artist_key', 'artist_name', 'example_tracks_json'})
    completed = set()
    for path in args.exclude_evidence:
        _, evidence = load_csv(path, {'artist_key', 'status'})
        completed.update(row['artist_key'] for row in evidence if row['status'] == 'supported')
    output = args.output
    write_header = not output.exists() or output.stat().st_size == 0
    if not write_header:
        _, existing = load_csv(output, set(FIELDS))
        completed.update(row['artist_key'] for row in existing)
    remaining = [row for row in queue if row['artist_key'] not in completed]
    print(f'Checking {len(remaining)} artist names against MusicBrainz.', flush=True)
    if not remaining:
        return
    whitelist = set(fetch('genre/all', fmt='txt').splitlines())
    if len(whitelist) < 100:
        raise ValueError('MusicBrainz genre vocabulary unexpectedly short')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('a', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        if write_header:
            writer.writeheader()
        for start in range(0, len(remaining), 10):
            results = batch_research(remaining[start:start + 10], whitelist)
            writer.writerows(results)
            stream.flush()
            if start % 50 == 0 or start + 10 >= len(remaining):
                print(f'{start + len(results)} / {len(remaining)} catalog checks complete.', flush=True)


if __name__ == '__main__':
    main()
