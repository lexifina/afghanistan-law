"""Reference texts named by the Constitution of Afghanistan (1382 / 2004), Article 7.

Article 7: "The state shall observe the United Nations Charter, inter-state agreements, as well as international
treaties to which Afghanistan has joined, and the Universal Declaration of Human Rights." Neither is published in
Dari or Pashto by the United Nations, so the English texts from un.org (an official UN language) are kept under
international/<name>/ (one Markdown file per article, a preamble file and a README). With --commit the script
makes one commit per instrument (Kind: reference).

With --pashto it instead writes the Pashto text of the Constitution (Article 16: Pashto and Dari are official) from
the Ministry of Justice page into قانون-اساسی/1382-قانون-اساسی-افغانستان/پښتو/ (one file per article; the
article headings are Pashto ordinals, numbered in page order and checked at every chapter start).

Usage (stdlib only, Python 3.10+), from the repository root:
    python tools/constitution/append.py --cache <dir> [--commit]
    python tools/constitution/append.py --cache <dir> --pashto [--commit]

The articles are parsed from the un.org page headings ("Article N") and paragraphs/list items (ordered-list items
get their number or letter). The sha256 of each fetched page is listed in the instrument's README.md.
"""
import argparse, hashlib, html, os, re, subprocess, sys, urllib.request
from html.parser import HTMLParser

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
UA = {'User-Agent': 'Mozilla/5.0 (compatible; law-text-archiver)'}


class Blocks(HTMLParser):
    """Headings, paragraphs and list items in document order; <br> splits a block; <ol> items get their number."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.buf, self.kind, self.ols = [], None, None, []

    def flush(self):
        if self.buf is not None:
            for txt in ''.join(self.buf).replace('\xa0', ' ').split('\x00'):
                txt = re.sub(r'\s+', ' ', txt).strip()
                if txt:
                    self.blocks.append((self.kind, txt))
        self.buf = None

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag in ('h1', 'h2', 'h3', 'h4', 'p'):
            self.flush(); self.buf, self.kind = [], tag
        elif tag == 'ol':
            self.flush(); self.ols.append(['latin' if 'latin' in (a.get('class') or '') else 'dec', 0])
        elif tag == 'li':
            self.flush()
            if self.ols:
                o = self.ols[-1]; o[1] += 1
                lab = '%d.' % o[1] if o[0] == 'dec' else '%s)' % chr(96 + o[1])
            else:
                lab = '-'
            self.buf, self.kind = [lab + ' '], 'li'
        elif tag == 'br' and self.buf is not None:
            self.buf.append('\x00')

    def handle_endtag(self, tag):
        if tag in ('h1', 'h2', 'h3', 'h4', 'p', 'li'):
            self.flush()
        elif tag == 'ol':
            self.flush()
            if self.ols:
                self.ols.pop()

    def handle_data(self, d):
        if self.buf is not None:
            self.buf.append(d)


def blocks(t, start, end):
    p = Blocks(); p.feed(t[start:end]); p.flush()
    return p.blocks


def parse_un(t, last_article):
    """Units (preamble + articles) and the chapter/section structure of a un.org/fr instrument page."""
    a = t.rfind('<h2', 0, t.find('>%s<' % PRE))
    la = t.find('>Article %s<' % last_article)
    b = min(x for x in (t.find('</section>', la), t.find('class="col-sm-3"', la), t.find('Note on Amendments', la)) if x > 0)
    units, struct, head, cur = [], [], None, None
    for kind, txt in blocks(t, a, b):
        am = re.fullmatch(r'Article (\d+)', txt) if kind[0] == 'h' else None
        if am:
            n = int(am.group(1))
            cur = {'key': 'art-%03d' % n, 'title': txt, 'body': []}
            units.append(cur)
            if head:
                struct.append((head, n)); head = None
        elif kind[0] == 'h' and txt == PRE:
            cur = {'key': 'preamble', 'title': PRE, 'body': []}; units.append(cur)
        elif kind[0] == 'h' and txt.startswith('Chapter'):
            head, cur = txt, None
        elif kind[0] == 'h' and not (cur and cur['key'] == 'preamble'):
            head = (head + ' / ' if head else '') + txt
        elif cur is not None:
            cur['body'].append(txt)
    return units, struct


def parse_un_note(t):
    a = t.find('</h2>', t.find('Note on Amendments'))
    b = min(x for x in (t.find('</section>', a), t.find('class="col-sm-3"', a)) if x > 0)
    return [x for k, x in blocks(t, a + 1, b) if k == 'p']


PRE = 'Preamble'
INSTRUMENTS = [
    dict(name='united-nations-charter', title='Charter of the United Nations',
         url='https://www.un.org/en/about-us/un-charter/full-text', last='111',
         author='United Nations Conference on International Organization <charter-1945@un.org.invalid>',
         date='1945-10-24', adopted='1945-06-26 (San Francisco)',
         text_as_of='1973-09-24 (amendments to Articles 23, 27, 61 and 109 in force 1965, 1968 and 1973)',
         body='United Nations; signed at San Francisco on 26 June 1945, in force 24 October 1945. '
              'Afghanistan has been a Member of the United Nations since 19 November 1946'),
    dict(name='universal-declaration-of-human-rights', title='Universal Declaration of Human Rights',
         url='https://www.un.org/en/about-us/universal-declaration-of-human-rights', last='30',
         author='United Nations General Assembly <resolution-217-a-iii@un.org.invalid>',
         date='1948-12-10', adopted='1948-12-10 (General Assembly resolution 217 A (III), Paris)', text_as_of='1948-12-10',
         body='United Nations General Assembly, resolution 217 A (III) of 10 December 1948'),
]


def fetch(url, path):
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            data = r.read()
        with open(path, 'wb') as f:
            f.write(data)
    with open(path, 'rb') as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def build(ins, cache):
    folder = os.path.join(ROOT, 'international', ins['name'])
    raw = fetch(ins['url'], os.path.join(cache, ins['name'] + '.html'))
    t = raw.decode('utf-8')
    units, struct = parse_un(t, ins['last'])
    notes = parse_un_note(t) if 'Note on Amendments' in t else []
    files = []
    for u in units:
        fn = u['key'] + '.md'
        write(os.path.join(folder, fn), '# %s\n\n%s\n' % (u['title'], '\n\n'.join(u['body'])))
        files.append((u['title'], fn))
    if notes:
        write(os.path.join(folder, 'note-on-amendments.md'), '# Note on Amendments\n\n%s\n' % '\n\n'.join(notes))
        files.append(('Note on Amendments (official note)', 'note-on-amendments.md'))
    arts = sum(1 for u in units if u['key'].startswith('art-'))
    lines = ['# %s' % ins['title'], '',
             'Reference text named by Article 7 of the Constitution of Afghanistan (1382 / 2004). It is not Afghan '
             'law published in the Official Gazette; it is kept here to read the Constitution.', '',
             '- Instrument: %s.' % ins['body'],
             '- Adopted: %s' % ins['adopted'],
             '- In force: %s' % ins['date'],
             '- Text as of: %s' % ins['text_as_of'],
             '- Language: English (an authentic UN language; no Dari or Pashto UN text)',
             '- Official source: <%s>' % ins['url'],
             '- sha256 of the source page: `%s`' % hashlib.sha256(raw).hexdigest(),
             '- Units: preamble and %d articles' % arts, '']
    if struct:
        lines += ['## Structure', '', '| Heading | First article |', '| --- | ---: |']
        lines += ['| %s | %d |' % (h.replace('|', '/'), n) for h, n in struct] + ['']
    lines += ['## Files', '', '| Provision | File |', '| --- | --- |']
    lines += ['| %s | [%s](%s) |' % (a, b, b) for a, b in files]
    write(os.path.join(folder, 'README.md'), '\n'.join(lines) + '\n')
    return arts


def commit(ins, arts):
    d = ins['date']
    name, mail = ins['author'][:-1].split(' <')
    env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=mail, GIT_AUTHOR_DATE='1970-01-01T12:00:00+0000',
               GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL='afghanistan-law@lexifina.com')
    env.pop('GIT_COMMITTER_DATE', None)
    msg = ('%s (reference text named by the Constitution)\n\n%s; preamble and %d articles, English text.\n'
           'Named by Article 7 of the Constitution of Afghanistan (1382 / 2004).\n\n' % (ins['title'], ins['body'], arts))
    msg += 'In-force: %s\nSource: %s\nKind: reference\n' % (d, ins['url'])
    if ins['text_as_of'][:10] != d:
        msg += 'Text-as-of: %s\n' % ins['text_as_of'][:10]
    msg += 'Date-note: author date clamped to 1970-01-01; true date %s\n' % d
    git = ['git', '-C', ROOT, '-c', 'user.name=Lexifina', '-c', 'user.email=afghanistan-law@lexifina.com']
    subprocess.run(git + ['add', '--sparse', 'international/' + ins['name'], 'tools/constitution/append.py'], check=True)
    subprocess.run(git + ['commit', '-q', '-m', msg], check=True, env=env)


PS_URL = ('https://moj.gov.af/ps/%D8%AF-%D8%A7%D9%81%D8%BA%D8%A7%D9%86%D8%B3%D8%AA%D8%A7%D9%86-%D9%86%D8%A7%D9%81%D8%B0-'
          '%D8%A7%D8%B3%D8%A7%D8%B3%D9%8A-%D9%82%D8%A7%D9%86%D9%88%D9%86')
PS_DIR = os.path.join('قانون-اساسی', '1382-قانون-اساسی-افغانستان', 'پښتو')
# Ordinal headings of the official page checked against their numbers (one per chapter start, and the last).
PS_CHECK = {1: 'لومړۍ', 22: 'دوه ويشتمه', 60: 'شپېتمه', 71: 'يو اويايمه', 81: 'يواتيايمه', 110: 'يوسلو لسمه',
            116: 'يوسلو شپاړسمه', 136: 'يوسلو شپږ دېرشمه', 143: 'يوسلو دري څلوېښتمه', 149: 'يوسلو نهه څلوېښتمه',
            151: 'يوسلو يو پنځوسمه', 157: 'يوسلو اوه پنځوسمه', 162: 'يوسلو دوه شپېتمه'}


def parse_pashto(t):
    """Paragraphs of the Ministry of Justice page; 'Nth ماده' paragraphs open articles, numbered in page order."""
    a = t.find('<div class="lead">')
    b = t.find('</div>', t.find('يوسلو دوه شپېتمه ماده'))
    ps = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x.replace('<br />', ' ')))).strip()
          for x in re.findall(r'<p[^>]*>(.*?)</p>', t[a:b], re.S)]
    ps = [x for x in ps if x]
    arts, struct, chap, cur = [], [], None, None
    for i, x in enumerate(ps):
        if re.search(r'ماده\s*:?\s*$', x) and len(x) < 40:
            cur = [len(arts) + 1, re.sub(r'\s*:\s*$', '', x), []]; arts.append(cur)
            if chap:
                struct.append((chap, cur[0])); chap = None
        elif re.search(r'فصل', x) and len(x) < 60:
            chap, cur = x, None
        elif chap is not None and cur is None:
            chap += ' - ' + x  # chapter title printed on its own line
        elif cur is not None:
            cur[2].append(x)
    assert len(arts) == 162, len(arts)
    for n, w in PS_CHECK.items():
        assert arts[n - 1][1].startswith(w), (n, arts[n - 1][1])
    return arts, struct


def build_pashto(cache):
    raw = fetch(PS_URL, os.path.join(cache, 'moj-pashto.html'))
    arts, struct = parse_pashto(raw.decode('utf-8'))
    folder = os.path.join(ROOT, PS_DIR)
    rows = []
    for n, head, body in arts:
        fn = 'ماده-%03d.md' % n
        write(os.path.join(folder, fn), '# %s\n\n%s\n' % (head, '\n\n'.join(body)))
        rows.append('| %d | %s | [%s](%s) |' % (n, head, fn, fn))
    lines = ['# د افغانستان اساسي قانون (پښتو متن)', '',
             'Pashto text of the Constitution of Afghanistan (1382 / 2004). Pashto and Dari are the official languages '
             '(Article 16); the Dari text is in the parent folder.', '',
             '- Source: Ministry of Justice of Afghanistan, "د افغانستان نافذ اساسي قانون", <%s>' % PS_URL,
             '- sha256 of the source page: `%s`' % hashlib.sha256(raw).hexdigest(),
             '- Units: %d articles (the page does not carry the preamble)' % len(arts),
             '- Promulgated and in force: 6 Dalw 1382 (2004-01-26), Article 162', '',
             '## Chapters', '', '| Chapter | First article |', '| --- | ---: |']
    lines += ['| %s | %d |' % (c, n) for c, n in struct]
    lines += ['', '## Files', '', '| Article | Heading | File |', '| ---: | --- | --- |'] + rows
    write(os.path.join(folder, 'README.md'), '\n'.join(lines) + '\n')
    return len(arts)


def commit_pashto(n):
    env = dict(os.environ, GIT_AUTHOR_NAME='قانون اساسی افغانستان (1382)',
               GIT_AUTHOR_EMAIL='constitution-1382@moj.gov.af.invalid', GIT_AUTHOR_DATE='2004-01-26T12:00:00+0430',
               GIT_COMMITTER_NAME='Lexifina', GIT_COMMITTER_EMAIL='afghanistan-law@lexifina.com')
    env.pop('GIT_COMMITTER_DATE', None)
    msg = ('د افغانستان اساسي قانون: پښتو متن\n\nPashto text of the Constitution of Afghanistan (1382 / 2004), %d '
           'articles, from the Ministry of Justice.\n\nIn-force: 2004-01-26\nSource: %s\nKind: constitution\n' % (n, PS_URL))
    git = ['git', '-C', ROOT, '-c', 'user.name=Lexifina', '-c', 'user.email=afghanistan-law@lexifina.com']
    subprocess.run(git + ['add', '--sparse', PS_DIR, 'tools/constitution/append.py'], check=True)
    subprocess.run(git + ['commit', '-q', '-m', msg], check=True, env=env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', required=True)
    ap.add_argument('--commit', action='store_true')
    ap.add_argument('--pashto', action='store_true', help='only the Pashto text of the Constitution')
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    if a.pashto:
        n = build_pashto(a.cache)
        print('pashto', n, 'articles')
        if a.commit:
            commit_pashto(n)
        return
    for ins in INSTRUMENTS:
        arts = build(ins, a.cache)
        print(ins['name'], arts, 'articles')
        if a.commit:
            commit(ins, arts)


if __name__ == '__main__':
    main()
