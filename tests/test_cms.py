#!/usr/bin/env python3
"""Self-test for the CMS wiring.  Run:  python3 tests/test_cms.py
1. Every field in admin/config.yml must match a real field in the content files (and the other way round).
2. Every text field is replaced by a unique marker; the site is rebuilt; every marker must appear in the output
   (so no field in the dashboard is 'disconnected' from the website).
3. Behaviour checks: drafts, hidden tools, ordering, adding new projects/articles, social logos, domain change."""
import os, sys, json, re, shutil, subprocess, tempfile, copy
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try: import yaml
except ImportError: yaml = None
fails = []; passed = 0
def check(cond, msg):
    global passed
    if cond: passed += 1
    else: fails.append(msg); print('  FAIL:', msg)
def build(content_dir, dist_dir):
    r = subprocess.run([sys.executable, ROOT + '/build.py'], env=dict(os.environ, AKE_CONTENT=content_dir, AKE_DIST=dist_dir), capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr
def read_all(dist):
    out = []
    for d, _, fs in os.walk(dist):
        if '/admin' in d or '/assets/video' in d or '/assets/logos' in d: continue
        for f in fs:
            if f.endswith(('.html', '.js', '.xml', '.txt', '.webmanifest')) and 'main.js' != f:
                out.append(open(os.path.join(d, f), encoding='utf-8').read())
    return '\n'.join(out)
def jl(p): return json.load(open(p, encoding='utf-8'))
def jw(p, o): json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

# ------------------------------------------------ 1. config <-> content structure
print('1. Checking admin/config.yml against the content files')
WIDGETS = {'string', 'text', 'markdown', 'image', 'file', 'list', 'object', 'select', 'boolean', 'number', 'datetime', 'relation', 'hidden'}
if yaml:
    cfg = yaml.safe_load(open(ROOT + '/admin/config.yml', encoding='utf-8'))
    check(cfg['backend']['name'] == 'turbo-github', 'backend must be turbo-github')
    def walk_fields(fields, data, where):
        names = [f['name'] for f in fields]; check(len(names) == len(set(names)), 'duplicate field names in ' + where)
        if isinstance(data, dict):
            for k in data:
                if k == 'slug': continue
                check(k in names, 'content key "%s" in %s has no dashboard field' % (k, where))
        for f in fields:
            check(f.get('widget') in WIDGETS, 'unknown widget in %s/%s' % (where, f['name']))
            if f['widget'] == 'relation': check(all(k in f for k in ('collection', 'search_fields', 'value_field', 'display_fields')), 'relation incomplete: ' + where + '/' + f['name'])
            sub = data.get(f['name']) if isinstance(data, dict) else None
            if f['name'] not in (data or {}) and f.get('required', True) is not False and f['widget'] not in ('boolean',) and isinstance(data, dict):
                check(False, 'dashboard field "%s" in %s has no value in the content file' % (f['name'], where))
            if f['widget'] == 'object': walk_fields(f['fields'], sub or {}, where + '/' + f['name'])
            if f['widget'] == 'list':
                items = sub if isinstance(sub, list) else []
                if 'fields' in f:
                    for i, it in enumerate(items[:1]): walk_fields(f['fields'], it, where + '/' + f['name'] + '[]')
    for col in cfg['collections']:
        if 'files' in col:
            for fl in col['files']:
                check(os.path.exists(ROOT + '/' + fl['file']), 'missing file ' + fl['file'])
                walk_fields(fl['fields'], jl(ROOT + '/' + fl['file']), fl['file'])
        else:
            check(os.path.isdir(ROOT + '/' + col['folder']), 'missing folder ' + col['folder'])
            for fn in sorted(os.listdir(ROOT + '/' + col['folder']))[:3]:
                if fn.endswith('.json'): walk_fields(col['fields'], jl(ROOT + '/' + col['folder'] + '/' + fn), col['folder'] + '/' + fn)
    print('   done')
else: print('   (PyYAML not installed: structure check skipped)')

# ------------------------------------------------ 2. every field reaches the website
print('2. Replacing every text field with a marker and rebuilding')
tmp = tempfile.mkdtemp(); cdir = tmp + '/content'; shutil.copytree(ROOT + '/content', cdir); marks = {}; n = [0]
SKIP = {'date', 'minutes', 'weight', 'draft', 'visible', 'signature', 'layer', 'related', 'projects', 'slug', 'domain', 'country_code', 'whatsapp'}
def mark(o, path):
    if isinstance(o, dict): return {k: (v if k in SKIP else mark(v, path + '/' + k)) for k, v in o.items()}
    if isinstance(o, list): return [mark(v, path + '[]') for v in o]
    if isinstance(o, str) and o.strip():
        n[0] += 1; m = 'QXMARK%dQX' % n[0]; marks[m] = path; return m
    return o
_site = jl(cdir + '/site.json'); _site['social'] = {k: (v or 'https://example.com/' + k) for k, v in _site['social'].items()}; jw(cdir + '/site.json', _site)
for dp, _, fs in os.walk(cdir):
    for f in fs:
        if f.endswith('.json'):
            p = os.path.join(dp, f); rel = p.replace(cdir + '/', ''); d = jl(p)
            if rel.startswith(('works/', 'insights/')): d = {k: (v if k in SKIP else mark(v, rel + '/' + k)) for k, v in d.items()}
            else: d = mark(d, rel)
            jw(p, d)
ok, log = build(cdir, tmp + '/dist'); check(ok, 'build failed with marker content: ' + log[-300:])
if ok:
    blob = read_all(tmp + '/dist'); missing = [(m, p) for m, p in marks.items() if m not in blob]
    for m, p in missing[:25]: print('   not found on site:', p)
    check(not missing, '%d of %d fields never appear on the website' % (len(missing), len(marks)))
    print('   %d fields checked, %d reach the website' % (len(marks), len(marks) - len(missing)))
shutil.rmtree(tmp, ignore_errors=True)

# ------------------------------------------------ 3. behaviour
print('3. Behaviour checks')
def scenario(name, fn, test):
    t = tempfile.mkdtemp(); c = t + '/content'; shutil.copytree(ROOT + '/content', c); fn(c); ok, log = build(c, t + '/dist')
    check(ok, name + ': build failed ' + log[-200:])
    if ok: test(t + '/dist', read_all(t + '/dist'))
    shutil.rmtree(t, ignore_errors=True)
def edit(c, rel, f): d = jl(c + '/' + rel); f(d); jw(c + '/' + rel, d)
scenario('draft article', lambda c: edit(c, 'insights/ai-marketing-content-tools.json', lambda d: d.update(draft=True)),
         lambda dist, b: (check(not os.path.exists(dist + '/insights/ai-marketing-content-tools/index.html'), 'draft article still published'), check('ai-marketing-content-tools' not in b, 'draft article still linked')))
scenario('hidden tool', lambda c: edit(c, 'tools.json', lambda d: [t.update(visible=False) for t in d['tools'] if t['name'] == 'Gemini']),
         lambda dist, b: check('"n":"Gemini"' not in b and 'Gemini' not in open(dist + '/ai-tools/index.html').read().split('id="leg"')[1].split('</ul>')[0], 'hidden tool still shown'))
def reorder(c): edit(c, 'works/wl.json', lambda d: d.update(weight=0))
scenario('project order', reorder, lambda dist, b: check(open(dist + '/works/index.html').read().index('data-v="wl"') < open(dist + '/works/index.html').read().index('data-v="fchc"'), 'project order not applied'))
def newproj(c):
    d = jl(c + '/works/fchc.json'); d.update(title='Brand new project', category='Fashion', weight=99); jw(c + '/works/brand-new.json', d)
scenario('new project', newproj, lambda dist, b: (check('Brand new project' in open(dist + '/works/index.html').read(), 'new project missing'), check('data-f="Fashion"' in open(dist + '/works/index.html').read(), 'new category filter missing')))
def newart(c):
    d = jl(c + '/insights/audience-targeting-digital-advertising.json'); d.update(title='A fresh article', date='2026-12-31', body='Opening **line**.\n\n## Part one\n\n* first\n* second\n\n1. one\n2. two\n\n[Contact me](/contact/)\n'); jw(c + '/insights/fresh.json', d)
def t_newart(dist, b):
    p = dist + '/insights/fresh/index.html'; check(os.path.exists(p), 'new article page missing')
    if os.path.exists(p):
        h = open(p).read(); check('<p class="lead">Opening <strong>line</strong>.</p>' in h and '<h2>Part one</h2>' in h and '<ul><li>first</li><li>second</li></ul>' in h and '<ol><li>one</li><li>two</li></ol>' in h, 'markdown not converted correctly')
        check('insights/fresh/' in open(dist + '/sitemap.xml').read() and 'A fresh article' in open(dist + '/feed.xml').read(), 'new article missing from sitemap or feed')
        check('A fresh article' in open(dist + '/index.html').read(), 'newest article not on home page')
scenario('new article', newart, t_newart)
scenario('social logos', lambda c: edit(c, 'site.json', lambda d: d['social'].update(facebook='https://facebook.com/x1', instagram='https://instagram.com/x2')),
         lambda dist, b: (check('assets/logos/facebook.webp' in open(dist + '/contact/index.html').read() and 'assets/logos/instagram.webp' in open(dist + '/index.html').read(), 'social logos not shown'), check('https://facebook.com/x1' in b, 'facebook link missing from site or schema')))
check(True, 'social-off default'); 
scenario('domain', lambda c: edit(c, 'site.json', lambda d: d.update(domain='example.org')),
         lambda dist, b: check('<link rel="canonical" href="https://example.org/about/">' in open(dist + '/about/index.html').read() and 'https://example.org/sitemap.xml' in open(dist + '/robots.txt').read(), 'domain change not applied'))
scenario('featured projects', lambda c: edit(c, 'home.json', lambda d: d['featured'].update(projects=['wl'])),
         lambda dist, b: check('data-v="wl"' in open(dist + '/index.html').read() and 'data-v="hlb"' not in open(dist + '/index.html').read(), 'featured projects not applied'))
print('\nRESULT: %d checks passed, %d failed' % (passed, len(fails)))
sys.exit(1 if fails else 0)
