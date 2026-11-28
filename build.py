#!/usr/bin/env python3
"""Site generator. Reads content/*.json (edited through the /admin dashboard) and templates/*.html,
and writes the finished website into dist/.  Uses only the Python standard library.
Run:  python3 build.py        (Cloudflare Pages runs this automatically on every deploy)"""
import json, os, re, sys, shutil, hashlib, datetime, urllib.parse, struct
ROOT = os.path.dirname(os.path.abspath(__file__)); C = os.environ.get('AKE_CONTENT', ROOT + '/content').rstrip('/') + '/'; T = ROOT + '/templates/'; DIST = os.environ.get('AKE_DIST', ROOT + '/dist').rstrip('/') + '/'

# ---------------------------------------------------------------- helpers
def fail(msg): print('BUILD ERROR: ' + msg); sys.exit(1)
def jload(path):
    try:
        with open(path, encoding='utf-8') as f: return json.load(f)
    except Exception as e: fail('Could not read %s (%s). Open the file in the dashboard and re-save it, or fix the JSON.' % (path.replace(ROOT + '/', ''), e))
def esc(s): return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
def get(ctx, path):
    cur = ctx
    for part in path.split('.'):
        try: cur = cur[int(part)] if isinstance(cur, list) else cur[part]
        except (KeyError, IndexError, ValueError, TypeError): fail('Template field {{%s}} has no value. Check the content files.' % path)
    return '' if cur is None else cur
def render(tpl, ctx):
    def r(m):
        if m.group(2) == 'B': return '{{B}}'
        v = get(ctx, m.group(2)); return str(v) if m.group(1) == '!' else esc(v)
    return re.sub(r'\{\{(!?)([\w.\-]+)\}\}', r, tpl)
def tpl(name, ctx): return render(open(T + name + '.html', encoding='utf-8').read(), ctx)
def dfmt(d, short=False):
    x = datetime.date.fromisoformat(str(d)); return x.strftime('%d %b %Y').upper() if short else x.strftime('%-d %B %Y')
def jld(o): return '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>'

# ---------------------------------------------------------------- content
S = jload(C + 'site.json'); HOME = jload(C + 'home.json'); ABOUT = jload(C + 'about.json'); SERV = jload(C + 'services.json')
TOOLS = jload(C + 'tools.json'); WP = jload(C + 'works_page.json'); IP = jload(C + 'insights_page.json'); CON = jload(C + 'contact.json'); PRIV = jload(C + 'privacy.json')
DOMAIN = S['domain'].replace('https://', '').replace('http://', '').strip('/'); SITE = 'https://' + DOMAIN + '/'
def folder(name):
    out = []
    for fn in sorted(os.listdir(C + name)):
        if not fn.endswith('.json'): continue
        d = jload(C + name + '/' + fn); d['slug'] = fn[:-5]
        if d.get('draft'): print('  (draft, not published) %s/%s' % (name, fn)); continue
        out.append(d)
    return out
WORKS = sorted(folder('works'), key=lambda w: (w.get('weight', 99), w['title']))
ARTS = sorted(folder('insights'), key=lambda a: (-datetime.date.fromisoformat(a['date']).toordinal(), a.get('weight', 99), a['title']))
for a in ARTS: a.setdefault('related', []); a.setdefault('category', 'Insights')

PAGES = ['home', 'about', 'services', 'ai-tools', 'works', 'insights', 'contact', 'privacy']
PATH = {'home': '', 'about': 'about/', 'services': 'services/', 'ai-tools': 'ai-tools/', 'works': 'works/', 'insights': 'insights/', 'contact': 'contact/', 'privacy': 'privacy/'}
for a in ARTS: PATH[a['slug']] = 'insights/' + a['slug'] + '/'
ALL = PAGES + [a['slug'] for a in ARTS]; AK = [a['slug'] for a in ARTS]
META = {k: (v['seo_title'], v['seo_description']) for k, v in [('home', HOME), ('about', ABOUT), ('services', SERV), ('ai-tools', TOOLS), ('works', WP), ('insights', IP), ('contact', CON), ('privacy', PRIV)]}
for a in ARTS: META[a['slug']] = (a.get('seo_title') or a['title'] + ' | ' + S['site_name'], a['description'])
NAV = [('home', 'Home'), ('about', 'About'), ('services', 'Services'), ('ai-tools', 'AI &amp; Tools'), ('works', 'Works'), ('insights', 'Insights'), ('contact', 'Contact')]

# ---------------------------------------------------------------- links, markdown
def href(u):
    u = (u or '').strip()
    if not u: return '#'
    if re.match(r'^(https?:|mailto:|tel:|#)', u): return u
    if u.startswith('/'):
        for k, p in PATH.items():
            if u == '/' + p: return '{{L:%s}}' % k
        return '{{B}}' + u.lstrip('/')
    return u
def media(u):
    u = (u or '').strip(); return ('{{B}}' + u.lstrip('/')) if u.startswith('/') else u
def inline(s):
    s = esc(s)
    s = re.sub(r'\\([\\`*_{}\[\]()#+\-.!])', lambda m: m.group(1), s)
    def lk(m):
        u = m.group(2).replace('&amp;', '&'); ext = u.startswith('http')
        return '<a href="%s"%s>%s</a>' % (esc(href(u)), ' target="_blank" rel="noopener"' if ext else '', m.group(1))
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lk, s)
    s = re.sub(r'\*\*(.+?)\*\*|__(.+?)__', lambda m: '<strong>' + (m.group(1) or m.group(2)) + '</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])|(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])', lambda m: '<em>' + (m.group(1) or m.group(2)) + '</em>', s)
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
def md(text, lead_first=False):
    out = []; lines = (text or '').replace('\r\n', '\n').split('\n'); i = 0; first = True
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip(): i += 1; continue
        m = re.match(r'^(#{1,6})\s+(.*)$', ln)
        if m: n = max(2, len(m.group(1))); out.append('<h%d>%s</h%d>' % (n, inline(m.group(2)), n)); i += 1; first = False; continue
        if re.match(r'^\s*([-*+])\s+', ln):
            items = []
            while i < len(lines) and re.match(r'^\s*([-*+])\s+', lines[i]): items.append('<li>' + inline(re.sub(r'^\s*[-*+]\s+', '', lines[i])) + '</li>'); i += 1
            out.append('<ul>' + ''.join(items) + '</ul>'); first = False; continue
        if re.match(r'^\s*\d+[.)]\s+', ln):
            items = []
            while i < len(lines) and re.match(r'^\s*\d+[.)]\s+', lines[i]): items.append('<li>' + inline(re.sub(r'^\s*\d+[.)]\s+', '', lines[i])) + '</li>'); i += 1
            out.append('<ol>' + ''.join(items) + '</ol>'); first = False; continue
        if ln.startswith('>'):
            q = []
            while i < len(lines) and lines[i].startswith('>'): q.append(lines[i].lstrip('> ')); i += 1
            out.append('<blockquote>' + inline(' '.join(q)) + '</blockquote>'); first = False; continue
        if re.match(r'^(-{3,}|\*{3,})$', ln.strip()): out.append('<hr>'); i += 1; continue
        im = re.match(r'^!\[([^\]]*)\]\(([^)\s]+)[^)]*\)$', ln.strip())
        if im: out.append('<figure class="art-img"><img src="%s" alt="%s" loading="lazy"></figure>' % (esc(media(im.group(2))), esc(im.group(1)))); i += 1; first = False; continue
        para = [ln]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(#{1,6}\s|\s*[-*+]\s|\s*\d+[.)]\s|>|!\[)', lines[i]): para.append(lines[i].rstrip()); i += 1
        out.append(('<p class="lead">' if (lead_first and first) else '<p>') + inline(' '.join(para)) + '</p>'); first = False
    return '\n'.join(out)

# ---------------------------------------------------------------- social
SC = S['social']; SOCIAL = [('facebook', 'Facebook'), ('x', 'X'), ('instagram', 'Instagram'), ('tiktok', 'TikTok'), ('linkedin', 'LinkedIn')]
ACTIVE = [(k, l, SC[k]) for k, l in SOCIAL if SC.get(k)]; SHOW_FOLLOW = len(ACTIVE) >= 2
def socials(v=''):
    li = ''.join('<li><a href="%s" target="_blank" rel="me noopener" aria-label="Follow %s on %s" title="Follow on %s"><img src="{{B}}assets/logos/%s.webp" alt="" width="48" height="48" loading="lazy" decoding="async"><span>%s</span></a></li>' % (esc(u), esc(S['site_name']), l, l, k, l) for k, l, u in ACTIVE)
    return '<ul class="soc%s" aria-label="Follow %s">%s</ul>' % (' ' + v if v else '', esc(S['site_name']), li)

# ---------------------------------------------------------------- renderers for lists
CONTACT = S['contact']; WA = CONTACT['whatsapp']
def portrait(eager):
    return '<div class="pf rv"><img src="%s" alt="%s" %s></div>' % (esc(media(ABOUT['portrait'])), esc(ABOUT['portrait_alt']), 'fetchpriority="high"' if eager else 'loading="lazy"')
def work_card(w):
    poster = ' poster="%s"' % esc(media(w['poster'])) if w.get('poster') else ''
    return ('<article class="rv" data-c="%s"><div class="vf"><video muted loop playsinline preload="none"%s data-v="%s" data-src="%s" aria-label="%s preview"></video>'
            '<button type="button" aria-label="Mute or unmute %s">\U0001F50A</button></div><small>%s · %s</small><h3>%s</h3><p>%s</p></article>') % (
            esc(w['category']), poster, esc(w['slug']), esc(media(w['video'])), esc(w['title']), esc(w['title']), esc(w['category']), esc(w['tools']), esc(w['title']), esc(w['description']))
def card(a): return '<a class="rv" href="{{L:%s}}"><b>%s · %s</b><strong>%s</strong><em>%s</em><i>Read →</i></a>' % (a['slug'], dfmt(a['date'], True), esc(a['category'].upper()), esc(a['title']), esc(a.get('summary', '')))
def expertise_html():
    out = ['<div class="ex" id="exl">']
    for i, e in enumerate(SERV['expertise']):
        hot = e.get('signature')
        out.append('<details class="rv%s"%s><summary><b>0%d</b><span>%s</span></summary><div class="bd"><p class="lead" style="margin:0">%s</p><ul>%s</ul></div></details>' % (
            ' hot' if hot else '', ' open' if hot else '', i + 1, esc(e['title']), esc(e['text']), ''.join('<li>%s</li>' % esc(c) for c in e.get('chips', []))))
    return ''.join(out) + '</div>'
def services_html():
    return '<div class="sv" id="svl">' + ''.join('<article class="rv"><b>%02d</b><h3>%s</h3><p>%s</p><small>%s</small><a class="enq" href="{{ENQ:%s}}" data-s="%s">%s</a></article>' % (
        i + 1, esc(s['title']), esc(s['text']), esc(s['tag']), s['title'], esc(s['title']), esc(SERV.get('enquire_label', 'Enquire about this'))) for i, s in enumerate(SERV['services'])) + '</div>'
def hmx_html():
    return '<div class="hmx">' + ''.join('<a class="rv" href="{{L:services}}"><b>0%d</b><span><strong>%s</strong><em>%s</em></span><i>→</i></a>' % (i + 1, esc(e['title']), esc(e.get('home_summary', ''))) for i, e in enumerate(SERV['expertise'])) + '</div>'
def glance_html():
    rows = [(r['label'], inline(r['value'])) for r in ABOUT['glance']['items']]
    prof = ['<a href="%s" rel="me noopener" target="_blank">%s</a>' % (esc(u), l) for k, l, u in ACTIVE]
    if SC.get('canva'): prof.append('<a href="%s" rel="me noopener" target="_blank">Portfolio on Canva</a>' % esc(SC['canva']))
    if prof: rows.append(('Profiles', ' · '.join(prof)))
    rows.append(('Contact', '<a href="mailto:%s">%s</a> · <a href="https://wa.me/%s" target="_blank" rel="noopener">WhatsApp</a>' % (esc(CONTACT['email']), esc(CONTACT['email']), WA)))
    return '<dl class="gl">' + ''.join('<div class="rv"><dt>%s</dt><dd>%s</dd></div>' % (esc(k), v) for k, v in rows) + '</dl>'
def xp(it):
    ul = '<ul>%s</ul>' % ''.join('<li>%s</li>' % esc(b) for b in it.get('bullets', [])) if it.get('bullets') else ''
    lk = '<p style="margin-top:14px"><a href="%s" target="_blank" rel="noopener" style="color:var(--blue);font-weight:600">%s</a></p>' % (esc(it['link_url']), esc(it['link_text'])) if it.get('link_url') and it.get('link_text') else ''
    return '<article class="xp rv"><div class="xd"><b>%s</b></div><div><h4>%s</h4><p class="org">%s</p>%s%s</div></article>' % (esc(it['date']), esc(it['title']), esc(it['org']), ul, lk)
def hl_html(): return '<div class="hl rv">' + ''.join('<div><b>%s</b><span>%s</span></div>' % (esc(h['big']), esc(h['caption'])) for h in ABOUT['experience']['highlights']) + '</div>'
def groups_html():
    return ''.join(('<h3 class="sb">%s</h3>' if i == 0 else '<h3 class="sb" style="margin-top:60px">%s</h3>') % esc(g['title']) + ''.join(xp(it) for it in g['items']) for i, g in enumerate(ABOUT['experience']['groups']))
VISIBLE = [t for t in TOOLS['tools'] if t.get('visible')]
def legend_html():
    names = TOOLS['layer_names']
    return '<ul class="leg" id="leg">' + ''.join('<li><button type="button" data-l="%d"><b>0%d</b><span><strong>%s</strong><em>%s</em></span></button></li>' % (k, k, esc(names[k - 1]), esc(' · '.join(t['name'] for t in VISIBLE if t['layer'] == k))) for k in (1, 2, 3)) + '</ul>'
def filters_html():
    cats = list(dict.fromkeys(w['category'] for w in WORKS))
    return '<div class="fl" id="fl" role="group" aria-label="Filter"><button aria-pressed="true" data-f="all">%s</button>%s</div>' % (esc(WP.get('all_label', 'All')), ''.join('<button aria-pressed="false" data-f="%s">%s</button>' % (esc(c), esc(c)) for c in cats))
def contact_list_html():
    rows = ['<li><span>Email</span><a href="mailto:%s">%s</a></li>' % (esc(CONTACT[k]), esc(CONTACT[k])) for k in ('email', 'email2') if CONTACT.get(k)]
    rows.append('<li><span>WhatsApp</span><a href="https://wa.me/%s">%s</a></li>' % (WA, esc(CONTACT['whatsapp_display'])))
    if SC.get('linkedin'): rows.append('<li><span>LinkedIn</span><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(SC['linkedin']), esc(re.sub(r'^https?://(www\.)?linkedin\.com/', '', SC['linkedin']).strip('/'))))
    rows.append('<li><span>Location</span><a href="%s" target="_blank" rel="noopener">%s · <span class="clk">GMT</span></a></li>' % (esc(CONTACT['map_link']), esc(CONTACT['location'])))
    return '<ul class="cl">' + ''.join(rows) + '</ul>'
def faq_html(): return ''.join('<details class="rv"><summary>%s</summary><p>%s</p></details>' % (esc(q['question']), esc(q['answer'])) for q in CON['faq']['items'])
def footer_contact():
    rows = ['<li><a href="mailto:%s">%s</a></li>' % (esc(CONTACT['email']), esc(CONTACT['email'])), '<li><a href="https://wa.me/%s">WhatsApp</a></li>' % WA]
    if SC.get('linkedin'): rows.append('<li><a href="%s" target="_blank" rel="me noopener">LinkedIn</a></li>' % esc(SC['linkedin']))
    rows += ['<li><a href="tel:+%s">%s</a></li>' % (WA, esc(CONTACT['phone_local'])), '<li>%s · <span class="clk">GMT</span></li>' % esc(CONTACT['location'])]
    return '<ul>' + ''.join(rows) + '</ul>'
def ticker_html():
    w = HOME['ticker']; unit = '<span>%s</span><span class="o">%s</span><span>%s</span><i>◢</i>' % tuple(esc(x) for x in w[:3])
    return '<div class="tk" aria-hidden="true"><div class="tt">' + unit * 8 + '</div></div>'
def share_html(a):
    u = urllib.parse.quote(SITE + PATH[a['slug']], safe=''); t = urllib.parse.quote(a['title'], safe='')
    L = [('Facebook', 'https://www.facebook.com/sharer/sharer.php?u=' + u, 'facebook'), ('X', 'https://twitter.com/intent/tweet?url=' + u + '&amp;text=' + t, 'x'), ('LinkedIn', 'https://www.linkedin.com/sharing/share-offsite/?url=' + u, 'linkedin')]
    return '<div class="share"><span>Share this article</span>' + ''.join('<a href="%s" target="_blank" rel="noopener noreferrer"><img src="{{B}}assets/logos/%s.webp" alt="" width="26" height="26" loading="lazy">%s</a>' % (h_, i, n) for n, h_, i in L) + '<a class="wa" href="https://wa.me/?text=%s%%20%s" target="_blank" rel="noopener noreferrer">WhatsApp</a></div>' % (t, u)
def author_html():
    return '<aside class="author" aria-label="About the author"><img src="%s" alt="%s" width="72" height="72" loading="lazy"><div><h3>Written by %s</h3><p>%s</p><a class="btn o" href="{{L:about}}">More about me</a></div></aside>' % (esc(media(ABOUT['portrait'])), esc(S['site_name']), esc(S['site_name']), esc(S.get('author_bio', '')))
def related_html(a):
    pick = [x for x in ARTS if x['slug'] in a['related'] and x['slug'] != a['slug']] or [x for x in ARTS if x['slug'] != a['slug']][:2]
    return '<aside class="related" aria-label="Related articles"><h2>Keep reading</h2><div class="insl rel">' + ''.join(card(x) for x in pick[:3]) + '</div></aside>'
def cta_html(): return tpl('cta', dict(site=S))

# ---------------------------------------------------------------- page bodies
def ctx(**k): return dict(site=S, **k)
def bodies(p):
    counts = dict(videos=len(WORKS), industries=len(set(w['category'] for w in WORKS)), tools=len(VISIBLE))
    if p == 'home':
        hero = dict(HOME['hero']); hero['primary_href'] = href(hero['primary_link']); hero['secondary_href'] = href(hero['secondary_link'])
        feat = [w for slug in HOME['featured']['projects'] for w in WORKS if w['slug'] == slug]
        return [tpl('hero', ctx(hero=hero, counts=counts)), ticker_html(), tpl('home_about', ctx(about_teaser=HOME['about_teaser'], portrait_block=portrait(False))),
                tpl('home_what', ctx(expertise_block=HOME['expertise_block'], hmx=hmx_html())), tpl('philosophy', ctx(philosophy=HOME['philosophy'])),
                tpl('featured', ctx(featured=HOME['featured'], featured_cards='<div class="wk wk3">' + ''.join(work_card(w) for w in feat) + '</div>')), tpl('statement', ctx(statement=HOME['statement'])),
                tpl('home_insights', ctx(insights_block=HOME['insights_block'], insight_cards='<div class="insl i3">' + ''.join(card(a) for a in ARTS[:3]) + '</div>')), cta_html()]
    if p == 'about':
        paras = ''.join('<p>%s</p>' % inline(x) for x in ABOUT['paragraphs'])
        return [tpl('about', ctx(about=ABOUT, portrait_block=portrait(True), paragraphs=paras)), tpl('glance', ctx(about=ABOUT, glance_rows=glance_html())),
                tpl('experience', ctx(about=ABOUT, highlights=hl_html(), groups=groups_html())), cta_html()]
    if p == 'services': return [tpl('services', ctx(services=SERV, expertise=expertise_html(), services_list=services_html())), cta_html()]
    if p == 'ai-tools': return [tpl('tools', ctx(tools=TOOLS, legend=legend_html())), tpl('ai_use', ctx(tools=TOOLS)), cta_html()]
    if p == 'works': return [tpl('works', ctx(works=WP, filters=filters_html(), work_cards='<div class="wk" id="wk">' + ''.join(work_card(w) for w in WORKS) + '</div>')), cta_html()]
    if p == 'insights': return [tpl('insights_index', ctx(insights_page=IP, insight_cards='<div class="insl">' + ''.join(card(a) for a in ARTS) + '</div>')), cta_html()]
    if p == 'contact':
        follow = '<div class="follow"><p>%s</p>%s</div>' % (esc(CON.get('follow_label', 'Follow me')), socials('lg')) if SHOW_FOLLOW else ''
        return [tpl('contact', ctx(contact=CON, contact_list=contact_list_html(), follow_block=follow)), tpl('faq', ctx(contact=CON, faq_items=faq_html()))]
    if p == 'privacy': return [tpl('privacy', ctx(privacy=PRIV, privacy_body=md(PRIV['body'], True)))]
    a = [x for x in ARTS if x['slug'] == p][0]
    hero_img = '<figure class="art-img"><img src="%s" alt="%s"></figure>' % (esc(media(a['featured_image'])), esc(a['title'])) if a.get('featured_image') else ''
    return [tpl('article', ctx(a=a, short_title=a['title'][:44], date_long=dfmt(a['date']), hero_image=hero_img, body=md(a['body'], True), share=share_html(a), author_box=author_html(), related=related_html(a))), cta_html()]

# ---------------------------------------------------------------- head, schema
PERSON_ID = SITE + '#person'; WEB_ID = SITE + '#website'
def person_ld():
    pr = S['profile']
    return {"@type": "Person", "@id": PERSON_ID, "name": S['site_name'], "alternateName": [pr['alternate_name']], "jobTitle": pr['job_title'], "description": pr['description'],
            "telephone": '+' + WA, "email": CONTACT['email'], "url": SITE, "image": SITE + ABOUT['portrait'].lstrip('/'),
            "address": {"@type": "PostalAddress", "addressLocality": pr['city'], "addressCountry": pr['country_code']},
            "worksFor": {"@type": "Organization", "name": pr['employer'], "founder": {"@id": PERSON_ID}}, "alumniOf": {"@type": "CollegeOrUniversity", "name": pr['university']},
            "sameAs": [u for _, _, u in ACTIVE] + ([SC['canva']] if SC.get('canva') else []), "knowsAbout": pr['knows_about'],
            "hasOccupation": {"@type": "Occupation", "name": pr['job_title'], "occupationLocation": {"@type": "City", "name": pr['city']}},
            "hasCredential": [{"@type": "EducationalOccupationalCredential", "name": c['name'], "credentialCategory": "certificate", "recognizedBy": {"@type": "Organization", "name": c['issuer']}, "dateCreated": c['date']} for c in ABOUT.get('certificates', [])],
            "mainEntityOfPage": {"@id": SITE + '#profile'},
            "contactPoint": {"@type": "ContactPoint", "contactType": "business enquiries", "email": CONTACT['email'], "telephone": '+' + WA, "areaServed": S['profile']['country_code'], "availableLanguage": "English"}}
STUB = {"@type": "Person", "@id": PERSON_ID, "name": S['site_name']}; WS_STUB = {"@type": "WebSite", "@id": WEB_ID, "name": S['site_name'], "url": SITE}
def ld_for(p):
    t, d = META[p]; url = SITE + PATH[p]; pt = {"name": t, "description": d, "inLanguage": "en-GH", "url": url, "isPartOf": WS_STUB}
    last = max([a['date'] for a in ARTS] + ['2026-11-25'])
    if p == 'home': g = [{"@type": "WebSite", "@id": WEB_ID, "name": S['site_name'], "alternateName": [S['alt_name']], "inLanguage": "en-GH", "publisher": {"@id": PERSON_ID}, "url": SITE}, dict({"@type": "ProfilePage", "@id": SITE + '#profile'}, **pt, dateModified=last, mainEntity={"@id": PERSON_ID}), person_ld()]
    elif p == 'about': g = [dict({"@type": "AboutPage", "@id": url + '#webpage'}, **pt, dateModified=last, about={"@id": PERSON_ID}, mainEntity={"@id": PERSON_ID}), dict(person_ld(), mainEntityOfPage={"@id": url + '#webpage'})]
    elif p == 'services': g = [dict({"@type": "CollectionPage"}, **pt, about=STUB)] + [{"@type": "Service", "name": s['title'], "description": s['text'], "serviceType": s['tag'], "url": url, "provider": STUB, "areaServed": [{"@type": "Country", "name": "Ghana"}, {"@type": "Place", "name": "Worldwide (remote services)"}]} for s in SERV['services']]
    elif p == 'contact': g = [dict({"@type": "ContactPage"}, **pt, about=STUB), {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q['question'], "acceptedAnswer": {"@type": "Answer", "text": q['answer']}} for q in CON['faq']['items']]}]
    elif p in AK:
        a = [x for x in ARTS if x['slug'] == p][0]; g = [{"@type": "Article", "headline": a['title'], "description": a['description'], "inLanguage": "en-GH", "author": STUB, "publisher": STUB, "datePublished": a['date'], "dateModified": a['date'], "isPartOf": WS_STUB, "mainEntityOfPage": url, "url": url, "image": [SITE + 'og-image.png']}]
    else: g = [dict({"@type": "CollectionPage" if p in ('works', 'insights') else "WebPage"}, **pt, author=STUB)]
    return jld({"@context": "https://schema.org", "@graph": g})
def crumb(p):
    if p == 'home': return ''
    items = [('Home', '')]
    if p in AK: items += [('Insights', 'insights/'), ([a for a in ARTS if a['slug'] == p][0]['title'], PATH[p])]
    else: items.append((dict(NAV, privacy='Privacy')[p].replace('&amp;', '&'), PATH[p]))
    return jld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]})
FONT = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;900&family=Space+Grotesk:wght@500;700&display=swap'
def head(p, P, css_v, extra_scripts=''):
    t, d = META[p]; url = SITE + PATH[p]; art = p in AK
    a = [x for x in ARTS if x['slug'] == p][0] if art else None
    og_img = SITE + 'og-image.png'
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<title>%s</title>\n<meta name="description" content="%s">\n'
            '<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">\n<meta name="author" content="%s"><meta name="theme-color" content="#315BFF">\n'
            '<meta property="og:type" content="%s"><meta property="og:site_name" content="%s | %s"><meta property="og:locale" content="en_GH">\n%s<meta property="og:title" content="%s"><meta property="og:description" content="%s">\n'
            '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s">\n'
            '<link rel="canonical" href="%s">\n<link rel="alternate" hreflang="en-gh" href="%s"><link rel="alternate" hreflang="x-default" href="%s">\n<meta property="og:url" content="%s">\n'
            '<meta property="og:image" content="%s"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="%s">\n<meta name="twitter:image" content="%s">\n%s\n'
            '<link rel="icon" type="image/svg+xml" href="%sfavicon/favicon.svg">\n<link rel="icon" type="image/png" sizes="32x32" href="%sfavicon/favicon-32.png">\n<link rel="apple-touch-icon" sizes="180x180" href="%sfavicon/apple-touch-icon.png">\n'
            '<link rel="manifest" href="%ssite.webmanifest">\n<link rel="alternate" type="application/rss+xml" title="%s | Insights" href="%sfeed.xml">\n'
            '<noscript><style>.rv{opacity:1!important;transform:none!important}</style></noscript>\n<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link rel="preload" as="style" href="%s"><link rel="stylesheet" href="%s" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="%s"></noscript>\n%s\n'
            '<link rel="stylesheet" href="%sassets/css/main.css?v=%s"><script>try{document.documentElement.setAttribute(\'data-theme\',localStorage.getItem(\'ake-theme2\')||\'light\')}catch(e){document.documentElement.setAttribute(\'data-theme\',\'light\')}</script>\n</head>') % (
            esc(t), esc(d), esc(S['site_name']), 'article' if art else 'website', esc(S['site_name']), esc(S['alt_name']),
            ('<meta property="article:published_time" content="%s"><meta property="article:author" content="%s">' % (a['date'], esc(S['site_name']))) if art else '', esc(t), esc(d), esc(t), esc(d),
            url, url, url, url, og_img, esc(S['site_name'] + ', ' + S['profile']['job_title'] + ' in ' + S['profile']['city']), og_img, crumb(p),
            P, P, P, P, esc(S['site_name']), P, FONT, FONT, FONT, ld_for(p), P, css_v)

# ---------------------------------------------------------------- page assembly
NK = lambda p: 'insights' if p in AK else p
def header_html(cur):
    lis = ''.join('<li><a href="{{L:%s}}" data-p="%s"%s>%s</a></li>' % (k, k, ' class="on" aria-current="page"' if k == cur else '', t) for k, t in NAV)
    return tpl('header_start', ctx()) + '<button id="mb" aria-expanded="false" aria-controls="nl" aria-label="Menu">☰</button><ul id="nl">' + lis + '<li><a class="btn" href="{{L:contact}}">%s</a></li></ul></nav></div><div id="pg" aria-hidden="true"></div></header>' % esc(S['nav_cta'])
def footer_html():
    follow = '<p class="ft-f">Follow</p>' + socials() if SHOW_FOLLOW else ''
    return tpl('footer', ctx(footer_tagline=esc(S['footer_tagline']) + '<br>' + esc(HOME['hero']['tagline']), footer_follow=follow, footer_contact=footer_contact()))
def resolve(h, p):
    P = '../' * PATH[p].count('/')
    for k in ALL: h = h.replace('{{L:%s}}' % k, (P or './') if k == 'home' else P + PATH[k])
    h = h.replace('{{L:cur}}', './').replace('{{B}}', P)
    return re.sub(r'\{\{ENQ:([^}]*)\}\}', lambda m: P + 'contact/?s=' + urllib.parse.quote('Enquiry: ' + m.group(1)), h)
def md5(path): return hashlib.md5(open(path, 'rb').read()).hexdigest()[:10]
def page_html(p, css_v, data_js, js_v):
    P = '../' * PATH[p].count('/')
    h = (head(p, P, css_v) + '<body data-base="%s">\n<a class="skip" href="#main">Skip to main content</a>\n' % P + tpl('sprite', {}) + '\n' + header_html(NK(p)) +
         '\n<main id="main" tabindex="-1">' + ''.join(bodies(p)) + '</main>\n' + tpl('top', {}) + '\n' + footer_html() +
         '\n<script src="%sassets/js/%s" defer></script><script src="%sassets/js/main.js?v=%s" defer></script></body></html>' % (P, data_js, P, js_v))
    h = resolve(h, p)
    left = re.findall(r'\{\{[^}]*\}\}', h)
    if left: fail('Unresolved placeholder %s on page "%s". Check the content files.' % (left[0], p))
    return h
def mp4_duration(path):
    try:
        d = open(path, 'rb').read(); i = d.find(b'mvhd')
        if i < 0: return None
        if d[i + 4] == 0: ts, dur = struct.unpack('>II', d[i + 16:i + 24])
        else: ts, dur = struct.unpack('>IQ', d[i + 24:i + 36])
        return round(dur / ts) if ts else None
    except Exception: return None
def xml(s): return esc(s)

def build():
    print('Building site for https://%s ...' % DOMAIN)
    shutil.rmtree(DIST, ignore_errors=True); os.makedirs(DIST)
    shutil.copytree(ROOT + '/assets', DIST + 'assets')
    if os.path.isdir(ROOT + '/static'):
        for n in os.listdir(ROOT + '/static'):
            s, d = ROOT + '/static/' + n, DIST + n
            shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy(s, d)
    if os.path.isdir(ROOT + '/admin'): shutil.copytree(ROOT + '/admin', DIST + 'admin')
    data = {"layers": [""] + TOOLS['layer_names'], "tools": [dict(n=t['name'], l=t['layer'], d=t['description'], u=t['usage'], v=1, logo=t.get('logo', '')) for t in VISIBLE]}
    dj = 'window.AKE=' + json.dumps(data, ensure_ascii=False) + ';'; data_js = 'data.' + hashlib.md5(dj.encode()).hexdigest()[:10] + '.js'
    open(DIST + 'assets/js/' + data_js, 'w', encoding='utf-8').write(dj)
    css_v, js_v = md5(DIST + 'assets/css/main.css'), md5(DIST + 'assets/js/main.js')
    for p in ALL:
        os.makedirs(DIST + PATH[p], exist_ok=True)
        open(DIST + PATH[p] + 'index.html', 'w', encoding='utf-8').write(page_html(p, css_v, data_js, js_v))
    last = max([a['date'] for a in ARTS] + ['2026-11-25']); ent = ''
    for p in ALL:
        extra = ''
        if p == 'about': extra = '    <image:image><image:loc>%s%s</image:loc><image:title>%s</image:title></image:image>\n' % (SITE, ABOUT['portrait'].lstrip('/'), xml(ABOUT['portrait_alt']))
        if p == 'works':
            for w in WORKS:
                du = mp4_duration(ROOT + w['video'])
                if w.get('poster') and du: extra += '    <video:video><video:thumbnail_loc>%s%s</video:thumbnail_loc><video:title>%s</video:title><video:description>%s</video:description><video:content_loc>%s%s</video:content_loc><video:duration>%d</video:duration><video:family_friendly>yes</video:family_friendly></video:video>\n' % (SITE, w['poster'].lstrip('/'), xml(w['title']), xml('AI-assisted motion content: ' + w['description'] + '. By ' + S['site_name'] + '.'), SITE, w['video'].lstrip('/'), du)
        lm = [a['date'] for a in ARTS if a['slug'] == p] or [last]
        ent += '  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>%s</priority>\n%s  </url>\n' % (SITE, PATH[p], lm[0], '1.0' if p == 'home' else '0.3' if p == 'privacy' else '0.7' if p in AK else '0.8', extra)
    open(DIST + 'sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">\n' + ent + '</urlset>\n')
    open(DIST + 'robots.txt', 'w').write('User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: %ssitemap.xml\n' % SITE)
    items = ''.join('<item><title>%s</title><link>%s%s</link><guid isPermaLink="true">%s%s</guid><pubDate>%s 09:00:00 GMT</pubDate><description>%s</description></item>' % (xml(a['title']), SITE, PATH[a['slug']], SITE, PATH[a['slug']], datetime.date.fromisoformat(a['date']).strftime('%a, %d %b %Y'), xml(a['description'])) for a in ARTS)
    open(DIST + 'feed.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>%s | Insights</title><link>%sinsights/</link><description>%s</description><language>en-gh</language>%s</channel></rss>\n' % (xml(S['site_name']), SITE, xml(IP['seo_description']), items))
    open(DIST + 'llms.txt', 'w', encoding='utf-8').write('# %s\n> %s\n\n## Pages\n%s\n## Contact\n- Email: %s\n- WhatsApp: +%s\n%s- Location: %s\n' % (S['site_name'], S['profile']['description'], ''.join('- [%s](%s%s): %s\n' % (META[p][0].split(' | ')[0], SITE, PATH[p], META[p][1]) for p in ALL), CONTACT['email'], WA, ('- LinkedIn: %s\n' % SC['linkedin']) if SC.get('linkedin') else '', CONTACT['location']))
    open(DIST + 'site.webmanifest', 'w', encoding='utf-8').write(json.dumps({"name": S['site_name'] + ' | ' + S['profile']['job_title'], "short_name": S['site_name'], "description": S['profile']['description'], "start_url": "./", "display": "standalone", "background_color": "#ffffff", "theme_color": "#315BFF", "icons": [{"src": "favicon/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}, {"src": "favicon/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, ensure_ascii=False))
    # warn about files that pages point to but do not exist
    missing = set()
    for p in ALL:
        h = open(DIST + PATH[p] + 'index.html', encoding='utf-8').read()
        for m in re.findall(r'(?:src|poster|data-src)="((?:\.\./)*assets/[^"?#]+)', h):
            if not os.path.exists(os.path.normpath(DIST + PATH[p] + m)): missing.add(m.replace('../', ''))
    for m in sorted(missing): print('  WARNING: a page refers to a file that does not exist: /' + m)
    print('Done: %d pages written to dist/ (%d works, %d articles).' % (len(ALL), len(WORKS), len(ARTS)))
if __name__ == '__main__': build()
