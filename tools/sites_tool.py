#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RADMatrix sites.json maintenance tool (Python 3, standard library only).

Commands (run from anywhere; paths are relative to this script):

  check [ID ...] [--all] [--disable-dead]
        Test the address of every active source (or only the IDs given;
        --all also tests inactive ones). Prints a table and writes a CSV
        report to tools/reports/. With --disable-dead, sources whose domain
        no longer exists, is parked/for sale, was taken over, or now redirects
        to an unrelated site are switched off in sites.json (a backup is kept).

  set ID URL [--no-check]
        Put a new address for a source, switch it on, and test it.
        Example:  set akwam https://akwam.ss/

  enable ID [ID ...]      switch sources on in sites.json
  disable ID [ID ...]     switch sources off in sites.json
  list                    show all sources with their address and on/off state

  deploy [--kodi-dir PATH]
        Copy sites.json into the RADMatrix addon installed in Kodi on this PC,
        and apply the same on/off states to Kodi's per-user copy, so changes
        work without reinstalling the zip. Restart the addon (or Kodi) after.

Status values in the report:
  OK          site answers normally
  MOVED       site answers, but redirects to a new domain with a similar name (new URL shown)
  SUSPECT     redirects to an unrelated domain (old domain probably expired or hijacked)
  CLOUDFLARE  site is online but shows a Cloudflare challenge page
  PARKED      domain is parked or listed for sale
  TAKEN_OVER  domain moved to a brand-protection registrar or shows a seizure page
  DEAD        domain does not exist any more (or has no address)
  ERROR       other problem (timeout, refused, HTTP error ...) - may be temporary
"""
from __future__ import print_function

import argparse
import concurrent.futures
import csv
import datetime
import json
import os
import re
import shutil
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
ADDON_ID = 'plugin.video.radmatrix'
SITES_JSON = os.path.join(PROJECT, ADDON_ID, 'resources', 'sites.json')
REPORT_DIR = os.path.join(HERE, 'reports')

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
DOH = 'https://dns.google/resolve?name=%s&type=%s'
TIMEOUT = 15
MAX_BODY = 200 * 1024

# Domain parking / for-sale services (nameservers or reverse DNS of the IP)
PARKING_MARKERS = ['parklogic', 'above.com', 'abovedomains', 'afternic', 'sedoparking',
                   'sedo.com', 'bodis', 'parkingcrew', 'dan.com', 'undeveloped',
                   'hugedomains', 'uniregistry', 'dnparking', 'parked', 'domainmarket']
# Brand-protection registrars commonly used when rights holders take a domain over
TAKEOVER_NS = ['markmonitor', 'cscdns', 'cscglobal']
PARKED_PAGE = ['domain is for sale', 'this domain may be for sale', 'buy this domain',
               'domain for sale', 'sedoparking', 'parklogic', 'this domain is parked',
               'parked free', 'domain has expired']
SEIZED_PAGE = ['this domain has been seized', 'domain has been seized',
               'alliance for creativity and entertainment', 'ace-anti-piracy',
               'alliance4creativity']
CF_PAGE = ['just a moment...', 'challenge-platform', 'cf-browser-verification',
           'attention required! | cloudflare']

BAD_STATUSES = ('DEAD', 'PARKED', 'TAKEN_OVER', 'SUSPECT')

USE_COLOR = True
COLORS = {'OK': '32', 'MOVED': '36', 'CLOUDFLARE': '33', 'PARKED': '31',
          'TAKEN_OVER': '31', 'DEAD': '31', 'SUSPECT': '31', 'ERROR': '35'}


# ---------------------------------------------------------------- sites.json

def load_sites(path=SITES_JSON):
    with open(path, 'r', encoding='utf-8-sig') as f:
        return json.load(f)


def save_sites(data, path=SITES_JSON, backup=True):
    if backup and os.path.exists(path):
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        bdir = os.path.join(HERE, 'backups')
        os.makedirs(bdir, exist_ok=True)
        shutil.copy2(path, os.path.join(bdir, 'sites_%s.json' % stamp))
    # same layout as the original file: 4-space indent, CRLF, no BOM
    text = json.dumps(data, indent=4, ensure_ascii=False).replace('\n', '\r\n')
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def normalize_url(url):
    url = url.strip()
    if not re.match(r'^https?://', url, re.I):
        url = 'https://' + url
    parts = urllib.parse.urlsplit(url)
    path = parts.path or '/'
    if not path.endswith('/'):
        path += '/'
    return urllib.parse.urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, '', ''))


# ---------------------------------------------------------------- network

def _ssl_ctx(verify=True):
    ctx = ssl.create_default_context()
    if not verify:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return ctx


def doh(name, rtype):
    """DNS over HTTPS (Google). Returns (status, [answers]) or (None, []) if unreachable.
    Status 0 = found, 3 = domain does not exist."""
    try:
        req = urllib.request.Request(DOH % (urllib.parse.quote(name), rtype),
                                     headers={'User-Agent': UA, 'Accept': 'application/dns-json'})
        with urllib.request.urlopen(req, timeout=10, context=_ssl_ctx()) as r:
            j = json.loads(r.read().decode('utf-8'))
        return j.get('Status'), [a.get('data', '') for a in j.get('Answer', [])]
    except Exception:
        return None, []


def system_resolve(host):
    try:
        return sorted({ai[4][0] for ai in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})
    except Exception:
        return []


def http_get(url, verify=True):
    """Returns dict(status, final_url, headers, body, error, bad_cert)."""
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'ar,en;q=0.8'})
    res = {'status': None, 'final_url': url, 'headers': {}, 'body': '', 'error': '', 'bad_cert': not verify}
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=_ssl_ctx(verify)) as r:
            res['status'] = r.status
            res['final_url'] = r.geturl()
            res['headers'] = {k.lower(): v for k, v in r.headers.items()}
            res['body'] = r.read(MAX_BODY).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        res['status'] = e.code
        res['final_url'] = e.geturl() or url
        res['headers'] = {k.lower(): v for k, v in (e.headers.items() if e.headers else [])}
        try:
            res['body'] = e.read(MAX_BODY).decode('utf-8', 'replace')
        except Exception:
            pass
    except urllib.error.URLError as e:
        reason = e.reason
        if verify and isinstance(reason, ssl.SSLCertVerificationError):
            return http_get(url, verify=False)
        res['error'] = str(reason)
    except ssl.SSLCertVerificationError:
        if verify:
            return http_get(url, verify=False)
        res['error'] = 'certificate error'
    except socket.timeout:
        res['error'] = 'timeout'
    except Exception as e:
        res['error'] = '%s: %s' % (type(e).__name__, e)
    return res


def registrable(host):
    labels = host.strip('.').split('.')
    return '.'.join(labels[-2:]) if len(labels) >= 2 else host


def bare(host):
    host = (host or '').lower()
    return host[4:] if host.startswith('www.') else host


def _core(host):
    """Name part of a host without www/subdomains/TLD, letters and digits only: www.faselhd.center -> faselhd"""
    labels = bare(host).strip('.').split('.')
    name = labels[-2] if len(labels) >= 2 else labels[0]
    return re.sub(r'[^a-z0-9]', '', name.lower())


def _common_len(a, b):
    """Length of the longest common substring of a and b."""
    best = 0
    for i in range(len(a)):
        for j in range(len(b)):
            k = 0
            while i + k < len(a) and j + k < len(b) and a[i + k] == b[j + k]:
                k += 1
            best = max(best, k)
    return best


def related_domain(site_id, old_host, new_host, min_common=5):
    """True when a redirect target looks like the same site under a new domain
    (same registrable domain, or a shared name part of 5+ characters)."""
    if registrable(bare(old_host)) == registrable(bare(new_host)):
        return True
    new = _core(new_host)
    for ref in (_core(old_host), re.sub(r'[^a-z0-9]', '', site_id.lower())):
        if ref and new and _common_len(ref, new) >= min_common:
            return True
    return False


def check_one(site_id, url):
    """Classify one source. Returns a result dict."""
    host = urllib.parse.urlsplit(url).hostname or ''
    out = {'id': site_id, 'url': url, 'status': 'ERROR', 'detail': '', 'new_url': '',
           'http': '', 'ip': ''}
    if not host:
        out['detail'] = 'no host in URL'
        return out

    # 1) DNS (via Google DNS-over-HTTPS, so ISP blocking does not skew results)
    st, answers = doh(host, 'A')
    ips = [a for a in answers if re.match(r'^\d+\.\d+\.\d+\.\d+$', a)]
    if st is None:                       # DoH unreachable -> use the PC's own DNS
        ips = system_resolve(host)
        st = 0 if ips else 3
    if st == 3 or not ips:
        out['status'] = 'DEAD'
        out['detail'] = 'domain does not exist' if st == 3 else 'domain has no address'
        return out
    out['ip'] = ips[0]

    # 2) Who controls the domain: parking services / brand-protection registrars
    _, ns = doh(registrable(host), 'NS')
    ns_txt = ' '.join(ns).lower()
    ptr_name = '.'.join(reversed(ips[0].split('.'))) + '.in-addr.arpa'
    _, ptr = doh(ptr_name, 'PTR')
    ptr_txt = ' '.join(ptr).lower()
    for m in TAKEOVER_NS:
        if m in ns_txt:
            out['status'] = 'TAKEN_OVER'
            out['detail'] = 'nameservers: %s' % ns_txt.split()[0].rstrip('.')
            return out
    for m in PARKING_MARKERS:
        if m in ns_txt or m in ptr_txt:
            out['status'] = 'PARKED'
            out['detail'] = 'parking service: %s' % (ns_txt.split()[0].rstrip('.') if m in ns_txt
                                                    else ptr_txt.split()[0].rstrip('.'))
            return out

    # 3) HTTP
    r = http_get(url)
    out['http'] = str(r['status'] or '')
    body = (r['body'] or '').lower()
    if r['error'] and r['status'] is None:
        out['status'] = 'ERROR'
        out['detail'] = r['error'][:120]
        return out
    if any(m in body for m in SEIZED_PAGE):
        out['status'] = 'TAKEN_OVER'
        out['detail'] = 'seizure / takedown page'
        return out
    if any(m in body for m in PARKED_PAGE) and len(body) < 60000:
        out['status'] = 'PARKED'
        out['detail'] = 'parking / for-sale page'
        return out
    is_cf = ('cloudflare' in r['headers'].get('server', '').lower() or 'cf-ray' in r['headers'])
    if r['status'] in (403, 429, 503) and (is_cf and any(m in body for m in CF_PAGE)
                                            or r['headers'].get('cf-mitigated') == 'challenge'):
        out['status'] = 'CLOUDFLARE'
        out['detail'] = 'online, Cloudflare challenge (HTTP %s)' % r['status']
        return out
    final_host = urllib.parse.urlsplit(r['final_url']).hostname or ''
    if r['status'] and 200 <= r['status'] < 400:
        if bare(final_host) != bare(host):
            if related_domain(site_id, host, final_host):
                out['status'] = 'MOVED'
                out['new_url'] = normalize_url('%s://%s/' % (urllib.parse.urlsplit(r['final_url']).scheme,
                                                             final_host))
                out['detail'] = 'redirects to %s' % final_host
            else:
                out['status'] = 'SUSPECT'
                out['detail'] = 'redirects to unrelated site %s - do not use' % final_host
        else:
            out['status'] = 'OK'
            out['detail'] = 'HTTP %s%s' % (r['status'], ', bad certificate' if r['bad_cert'] else '')
        return out
    out['status'] = 'ERROR'
    out['detail'] = 'HTTP %s' % r['status']
    return out


# ---------------------------------------------------------------- output

def paint(status, text):
    if not USE_COLOR:
        return text
    return '\033[%sm%s\033[0m' % (COLORS.get(status, '0'), text)


def print_table(results):
    order = {s: i for i, s in enumerate(['DEAD', 'PARKED', 'TAKEN_OVER', 'SUSPECT', 'ERROR', 'CLOUDFLARE', 'MOVED', 'OK'])}
    results = sorted(results, key=lambda r: (order.get(r['status'], 99), r['id']))
    w = max([len(r['id']) for r in results] + [6])
    print()
    print('%-*s  %-10s  %s' % (w, 'SOURCE', 'STATUS', 'DETAIL'))
    print('-' * (w + 60))
    for r in results:
        detail = r['detail']
        if r['new_url']:
            detail += '  -> ' + r['new_url']
        print('%-*s  %s  %s' % (w, r['id'], paint(r['status'], '%-10s' % r['status']), detail))
    counts = {}
    for r in results:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    print('-' * (w + 60))
    print('  '.join('%s: %d' % (k, counts[k]) for k in sorted(counts, key=lambda k: order.get(k, 99))))


def write_report(results):
    os.makedirs(REPORT_DIR, exist_ok=True)
    path = os.path.join(REPORT_DIR, 'sites_report_%s.csv' % datetime.datetime.now().strftime('%Y%m%d_%H%M'))
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'status', 'url', 'new_url', 'detail', 'http', 'ip'])
        w.writeheader()
        for r in sorted(results, key=lambda r: r['id']):
            w.writerow({k: r.get(k, '') for k in w.fieldnames})
    return path


# ---------------------------------------------------------------- commands

def run_checks(items, workers=16):
    results = []
    total = len(items)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(check_one, sid, url): sid for sid, url in items}
        for i, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            try:
                results.append(fut.result())
            except Exception as e:      # never let one site stop the run
                results.append({'id': futs[fut], 'url': '', 'status': 'ERROR',
                                'detail': str(e)[:120], 'new_url': '', 'http': '', 'ip': ''})
            sys.stdout.write('\r  checked %d/%d' % (i, total))
            sys.stdout.flush()
    sys.stdout.write('\n')
    return results


def cmd_check(args):
    data = load_sites()
    sites = data['sites']
    unknown = [i for i in args.ids if i not in sites]
    if unknown:
        print('Unknown source id(s): %s' % ', '.join(unknown))
        return 2
    ids = args.ids or [k for k, v in sites.items() if args.all or v.get('active') == 'True']
    items = [(k, sites[k].get('url', '')) for k in ids]
    print('Checking %d source(s) from %s ...' % (len(items), SITES_JSON))
    results = run_checks(items)
    print_table(results)
    print('\nReport saved: %s' % write_report(results))

    if args.disable_dead:
        bad = [r['id'] for r in results if r['status'] in BAD_STATUSES and sites[r['id']].get('active') == 'True']
        if bad:
            for sid in bad:
                sites[sid]['active'] = 'False'
            save_sites(data)
            print('Switched off %d source(s): %s' % (len(bad), ', '.join(sorted(bad))))
            print('Run "deploy" to apply this to Kodi on this PC.')
        else:
            print('Nothing to switch off.')
    else:
        nbad = sum(1 for r in results if r['status'] in BAD_STATUSES)
        if nbad:
            print('Tip: run "check --disable-dead" to switch off the %d dead/parked/taken-over/suspect source(s).' % nbad)
    return 0


def cmd_set(args):
    data = load_sites()
    sites = data['sites']
    if args.id not in sites:
        print('Unknown source id: %s' % args.id)
        print('Known ids: %s' % ', '.join(sorted(sites)))
        return 2
    new = normalize_url(args.url)
    old = sites[args.id].get('url', '')
    sites[args.id]['url'] = new
    sites[args.id]['active'] = 'True'
    save_sites(data)
    print('%s: %s  ->  %s  (switched on)' % (args.id, old, new))
    if not args.no_check:
        r = check_one(args.id, new)
        print_table([r])
        if r['status'] in BAD_STATUSES:
            print('Warning: the new address does not look usable. It was saved anyway.')
    print('Run "deploy" to apply this to Kodi on this PC.')
    return 0


def cmd_toggle(args, state):
    data = load_sites()
    sites = data['sites']
    unknown = [i for i in args.ids if i not in sites]
    if unknown:
        print('Unknown source id(s): %s' % ', '.join(unknown))
        return 2
    for sid in args.ids:
        sites[sid]['active'] = state
    save_sites(data)
    print('%s: %s' % ('Switched on' if state == 'True' else 'Switched off', ', '.join(args.ids)))
    print('Run "deploy" to apply this to Kodi on this PC.')
    return 0


def cmd_list(args):
    sites = load_sites()['sites']
    w = max(len(k) for k in sites)
    for k in sorted(sites):
        v = sites[k]
        print('%-*s  %-3s  %s' % (w, k, 'on' if v.get('active') == 'True' else 'off', v.get('url', '')))
    return 0


def kodi_dirs(explicit=None):
    """Possible Kodi data folders on this PC (normal install and Microsoft Store install)."""
    cands = []
    if explicit:
        cands.append(explicit)
    appdata = os.environ.get('APPDATA')
    if appdata:
        cands.append(os.path.join(appdata, 'Kodi'))
    local = os.environ.get('LOCALAPPDATA')
    if local:
        pk = os.path.join(local, 'Packages')
        if os.path.isdir(pk):
            for d in os.listdir(pk):
                if d.lower().startswith('xbmcfoundation.kodi'):
                    cands.append(os.path.join(pk, d, 'LocalCache', 'Roaming', 'Kodi'))
    home = os.path.expanduser('~')
    cands += [os.path.join(home, '.kodi'),
              os.path.join(home, 'Library', 'Application Support', 'Kodi')]
    return [c for c in cands if os.path.isdir(os.path.join(c, 'addons', ADDON_ID))]


def cmd_deploy(args):
    found = kodi_dirs(args.kodi_dir)
    if not found:
        print('RADMatrix is not installed in any Kodi folder found on this PC.')
        print('Install dist\\%s-<version>.zip in Kodi first, or pass --kodi-dir "<Kodi data folder>".' % ADDON_ID)
        return 1
    data = load_sites()
    for kd in found:
        dst = os.path.join(kd, 'addons', ADDON_ID, 'resources', 'sites.json')
        shutil.copy2(SITES_JSON, dst)
        print('Updated %s' % dst)
        # Kodi keeps a per-user copy holding the on/off choices; align it.
        user = os.path.join(kd, 'userdata', 'addon_data', ADDON_ID, 'sites.json')
        if os.path.exists(user):
            try:
                udata = load_sites(user)
                changed = 0
                for sid, v in data['sites'].items():
                    u = udata.setdefault('sites', {}).get(sid)
                    if u is None:
                        udata['sites'][sid] = dict(v)
                        changed += 1
                    elif u.get('active') != v.get('active'):
                        u['active'] = v.get('active')
                        changed += 1
                if changed:
                    with open(user, 'w', encoding='utf-8', newline='') as f:
                        f.write(json.dumps(udata, indent=4, ensure_ascii=False))
                print('Updated %s (%d change(s))' % (user, changed))
            except Exception as e:
                print('Could not update %s: %s' % (user, e))
    print('Done. Close and reopen RADMatrix in Kodi (or restart Kodi) to use the new list.')
    return 0


def main(argv=None):
    global USE_COLOR
    p = argparse.ArgumentParser(description='Maintain RADMatrix sites.json',
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split('Status values')[0].split('Commands', 1)[-1])
    p.add_argument('--no-color', action='store_true', help='plain output')
    sub = p.add_subparsers(dest='cmd')

    c = sub.add_parser('check', help='test source addresses')
    c.add_argument('ids', nargs='*')
    c.add_argument('--all', action='store_true', help='also test inactive sources')
    c.add_argument('--disable-dead', action='store_true', help='switch off dead/parked/taken-over sources')

    s = sub.add_parser('set', help='set a new address for a source')
    s.add_argument('id')
    s.add_argument('url')
    s.add_argument('--no-check', action='store_true')

    e = sub.add_parser('enable', help='switch sources on')
    e.add_argument('ids', nargs='+')
    d = sub.add_parser('disable', help='switch sources off')
    d.add_argument('ids', nargs='+')
    sub.add_parser('list', help='list sources')
    dp = sub.add_parser('deploy', help='copy sites.json into Kodi on this PC')
    dp.add_argument('--kodi-dir', help='Kodi data folder, if not the standard one')

    args = p.parse_args(argv)
    USE_COLOR = not args.no_color and (sys.stdout.isatty() or os.environ.get('FORCE_COLOR'))
    if USE_COLOR and os.name == 'nt':
        os.system('')               # turns on colour support in the Windows console
    try:
        sys.stdout.reconfigure(errors='replace')
    except Exception:
        pass

    if args.cmd == 'check':
        return cmd_check(args)
    if args.cmd == 'set':
        return cmd_set(args)
    if args.cmd == 'enable':
        return cmd_toggle(args, 'True')
    if args.cmd == 'disable':
        return cmd_toggle(args, 'False')
    if args.cmd == 'list':
        return cmd_list(args)
    if args.cmd == 'deploy':
        return cmd_deploy(args)
    p.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
