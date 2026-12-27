"""Prepare public-domain map geometry or a private, indexed DB-IP country database.

No peer addresses are downloaded, stored or published by this tool.
"""
import argparse
import csv
import gzip
import io
import ipaddress
import json
from pathlib import Path
import sqlite3
from urllib.request import urlopen

WORLD = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_110m_admin_0_countries.geojson'


def world(output):
    with urlopen(WORLD, timeout=60) as response:
        source = json.load(response)
    countries = []
    for feature in source['features']:
        p, g = feature['properties'], feature['geometry']
        code = p['ISO_A2'] if p['ISO_A2'] != '-99' else p['ISO_A2_EH']
        if code == '-99':
            code = {'France': 'FR', 'Norway': 'NO', 'Somaliland': 'SO', 'Kosovo': 'XK'}.get(p['ADMIN'], p['POSTAL'])
        polygons = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        paths = []
        for polygon in polygons:
            for ring in polygon:
                paths.append('M' + 'L'.join(f'{(lon+180)*2.5:.1f},{(90-lat)*2.5:.1f}' for lon, lat in ring) + 'Z')
        countries.append({'code': code, 'name': p['NAME_EN'], 'region': p['CONTINENT'],
                          'x': round((p['LABEL_X']+180)*2.5, 1), 'y': round((90-p['LABEL_Y'])*2.5, 1),
                          'path': ''.join(paths)})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({'source': WORLD, 'license': 'Public domain — Natural Earth',
                                 'countries': countries}, separators=(',', ':')) + '\n')


def database(source, output, edition):
    if output.exists():
        raise SystemExit('Choose a new database path; never overwrite the active database.')
    output.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(output) as db:
        db.execute('CREATE TABLE ranges(start BLOB PRIMARY KEY, end BLOB NOT NULL, country TEXT NOT NULL) WITHOUT ROWID')
        db.execute('CREATE TABLE metadata(edition TEXT NOT NULL)')
        db.execute('INSERT INTO metadata VALUES(?)', (edition,))
        with gzip.open(source, 'rt', newline='') as stream:
            rows = csv.reader(stream)
            def records():
                for start, end, country in rows:
                    first, last = ipaddress.ip_address(start), ipaddress.ip_address(end)
                    if first.version != last.version or first > last or len(country) != 2 or not country.isupper():
                        raise ValueError('Invalid country range')
                    yield first.version.to_bytes(1, 'big') + first.packed, last.version.to_bytes(1, 'big') + last.packed, country
            db.executemany('INSERT INTO ranges VALUES(?,?,?)', records())
        count = db.execute('SELECT count(*) FROM ranges').fetchone()[0]
        if count < 100000:
            raise ValueError('Incomplete country database')
    print(f'Prepared {count:,} country ranges ({edition}). No node addresses stored.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--world', type=Path)
    parser.add_argument('--country-csv', type=Path)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--edition')
    args = parser.parse_args()
    if args.world:
        world(args.world)
    elif args.country_csv and args.database and args.edition:
        database(args.country_csv, args.database, args.edition)
    else:
        parser.error('Use --world PATH or --country-csv PATH --database NEW_PATH --edition YYYY-MM')
