from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import quote
import argparse
import base64
import gzip
import hashlib
import html
import json
import shutil
import re
import unicodedata
import zipfile

SRC = Path(__file__).resolve().parent
WEB = SRC / 'web'
DATA = SRC / 'catalog'
CATALOG = DATA / 'atlas.json'
OFFICIAL_MEDIA = 'https://tsimage.miniavatar.top/'
DETAIL_SIZE = 28
TEXT_SIZE = 4900
TITLE_SIZE = 1200
SEARCH_PARTS = 512
HAN_LIMIT = 4
RANGES = {"ccf":"CCF A"}

def media_paths(d, kits=False):
    for g in d['screening']:
        yield clean_path('thumbs/'+g['id']+'.webp')
        yield clean_path('figures/'+g['id']+'.png')
    for v in d.get('publicArt',{}).values():
        yield clean_path(v['mini'])
        if v.get('media')=='slides' and v['pages']>1:
            if not v['path'].endswith(f"-{v['cover']:03d}.webp"):
                raise ValueError(v['path'])
            for i in range(1,v['pages']+1):
                yield clean_path(re.sub(r'-\d{3}\.webp$',f'-{i:03d}.webp',v['path']))
        else:
            yield clean_path(v['path'])
    if kits:
        for v in d.get('templates',[]):
            for ext in ('png','py','csv','svg','pdf'):
                yield clean_path('templates/'+v['folder']+'/'+v['name']+'.'+ext)

def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',',':'), allow_nan=False).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')

def read(file):
    path = Path(file)
    data = path.read_bytes()
    if path.suffix == '.gz':
        data = gzip.decompress(data)
    return json.loads(data.decode('utf-8-sig'))

def clean(text):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',text).lower())

def atom(file, blob):
    file.parent.mkdir(parents=True,exist_ok=True)
    raw = blob.encode('utf8') if isinstance(blob,str) else blob
    if file.is_file() and file.stat().st_size == len(raw) and file.read_bytes() == raw:
        return
    tmp = file.with_name(file.name+'.tmp')
    tmp.write_bytes(raw)
    tmp.replace(file)

def pack(file, pairs):
    file.parent.mkdir(parents=True,exist_ok=True)
    temp = file.with_name(file.name+'.part')
    with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for src,dest in pairs:
            info = zipfile.ZipInfo(dest)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, src if isinstance(src,bytes) else src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=4)
    temp.replace(file)

def compress(file):
    atom(file.with_name(file.name+'.gz'),gzip.compress(file.read_bytes(),compresslevel=7,mtime=0))

def stage_media(source, target, link):
    if target.is_file() and (source.samefile(target) or not link and source.stat().st_size==target.stat().st_size and source.stat().st_mtime_ns==target.stat().st_mtime_ns):
        return
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp = target.with_name(target.name+'.part')
    if tmp.exists():
        raise FileExistsError(tmp)
    if link:
        try:
            tmp.hardlink_to(source)
        except OSError:
            shutil.copy2(source,tmp)
    else:
        shutil.copy2(source,tmp)
    tmp.replace(target)

def clean_path(s):
    if not re.fullmatch(r'[\w./+ -]+',s) or '..' in s or s.startswith('/'):
        raise ValueError(s)
    return s

def inline_attr(s):
    return html.escape(str(s),quote=True)

def query_terms(data):
    keep = set('abcdefghijklmnopqrstuvwxyz0123456789')
    counts = Counter()
    pieces = re.compile(r'[^\W_]+(?:-[^\W_]+)*')
    for pid,p in data['papers'].items():
        name = clean(p['alias'])
        keep.update(name[:i] for i in range(3,min(24,len(name))+1))
        keep.update(map(clean,[pid,p['alias'],p['short'],str(p['year'])]))
        keep.update(clean(str(p[k])) for k in ('doi','arxiv') if p.get(k))
        keep.update(map(clean,pieces.findall(p['title'])))
        counts.update(map(clean,pieces.findall(p.get('authors') or '')))
    for g in data['screening']:
        keep.add(clean(g['id']))
        keep.update(map(clean,g.get('mentions') or ()))
        keep.update(map(clean,g.get('metrics') or ()))
        keep.update(map(clean,g.get('keywords') or ()))
        counts.update(map(clean,pieces.findall(g.get('cap') or '')))
    keep.update(w for w,n in counts.items() if n>=3)
    keep.update(map(clean,data['tasks'].values()))
    for name in ['topics','layouts','marks']:
        keep.update(clean(row['label']) for row in data[name].values())
    return {w for w in keep if 1<=len(w)<=48}

def search_index(data, aliases, papers, captions, send):
    groups = {}
    for words in aliases:
        for word in words:
            groups[word] = list(dict.fromkeys(groups.get(word,[])+words))
    terms = query_terms(data)
    han = re.compile(r'[\u4e00-\u9fff]+')
    phrases = {s for rows in (papers,captions) for text in rows for s in han.findall(text)}
    for phrase in phrases:
        terms.update(phrase[i:i+n] for n in range(1,HAN_LIMIT+1) for i in range(len(phrase)-n+1))
    keys = {w:[w] for w in terms if w not in groups}
    for words in groups.values():
        keys['+'.join(words)] = words
    tree = {}
    for key,terms in keys.items():
        for term in terms:
            branch = tree
            for c in term:
                branch = branch.setdefault(c,{})
            branch.setdefault('',[]).append(key)
    found = {key:[[],[]] for key in keys}
    for slot,rows in enumerate((papers,captions)):
        last = defaultdict(int)
        for i,text in enumerate(rows):
            hits = set()
            for pos,c in enumerate(text):
                branch = tree.get(c)
                while branch:
                    if '' in branch:
                        hits.update(branch[''])
                    pos += 1
                    if pos==len(text):
                        break
                    branch = branch.get(text[pos])
            for key in hits:
                found[key][slot].append(i-last[key])
                last[key]=i
    buckets = [{} for _ in range(SEARCH_PARTS)]
    for key in sorted(found):
        number = 0
        for c in key[:6]:
            number = (number*131+ord(c))%SEARCH_PARTS
        buckets[number]['-'+key] = found[key]
    for i,bucket in enumerate(buckets):
        send('q/'+str(i),bucket)

def index_source(d, location, entry, edition, config, local=None, palettes=None):
    def palette(key):
        values=(palettes or {}).get(key,[])
        return ''.join(v[1:].upper() for v in values if re.fullmatch(r'#[0-9a-fA-F]{6}',v))[:36]
    directions=read(DATA/'directions.json')
    raw = d['papers']
    meta = d['summary']
    source = list(d['screening'])
    config['hasCaptions'] = any(g.get('cap') for g in source)
    def send(name, obj):
        atom(location/(name+'.js'),'window.atlasReceive('+js(name)+','+js(obj)+')\n')
    def selected(row, names):
        return {k:row[k] for k in names.split() if row.get(k) not in (None,False,'',[])}
    details = defaultdict(lambda:dict(papers={},figures={}))
    branches = {k:i for i,k in enumerate(raw)}
    tags = [*d['topics']]
    topics = {k:i for i,k in enumerate(tags)}
    tasks = list(d['tasks'])
    scopes = sorted({p.get('tsScope') for p in raw.values() if p.get('tsScope')})
    venues = sorted({(p['venue'],p['short'],p['sourceType']) for p in raw.values()},key=lambda a:a[1].lower())
    venue_ids = {s:i for i,s in enumerate(venues)}
    layouts = ['']+list(d['layouts'])
    marks = d['marks']
    cards = defaultdict(list)
    for g in source:
        cards[g['pid']].append(g)
    choices = {x['id']:x for x in d['curated']}
    kits = {t['key']:t['name'] for t in d['templates']}
    top = {**d.get('displayOrder',{}),**{x:idx for idx,x in enumerate(choices)}}
    paper_core = []
    title_pages = []
    paper_text = []
    if len(tasks)>31:raise ValueError('Task bitmap size')
    for pid,p in raw.items():
        idx = branches[pid]
        if not re.fullmatch(r'[A-Za-z0-9._-]+',pid):
            raise ValueError(pid)
        vi = venue_ids[p['venue'],p['short'],p['sourceType']]
        mask = sum(1<<tasks.index(k) for k in set(p['tasks']))
        tier = (scopes.index(p['tsScope'])+1) if p['tsfm'] else 0
        flags = int(bool(p['pdf'])) + 2*int(bool(p.get('extras'))) + 4*int(bool(p.get('legacy')))
        paper_core.append([pid,p['alias'],vi,p['year'],mask,tier,p['count'],flags])
        note = selected(p,'title authors reason track doi url pdf pdfOffset source main mainExtra pages version comment evidence evidence_repo version_title version_authors related relatedLabel pubYear license arxiv online_date')
        if p.get('ccf'):
            note['event'] = p['ccf'].get('eventYear') if p['ccf'].get('basis') != '卷期' else ''
            note['carrier'] = p['ccf']['publishedIn']
            note['program'] = p['ccf'].get('evidence')
        media = [d['publicArt'][k] for k in p.get('extras',[])]
        attached = [[v['id'],{'poster':'Poster','slides':'PPT'}[v['media']]] for v in media if v['media'] in ('poster','slides')]
        if attached:
            note['media']=attached
        if local and pid in local:
            note['local'] = clean_path(local[pid])
        details[idx//DETAIL_SIZE]['papers'][pid] = note
        title_pages.append([p['title'],p.get('authors','')[:150],p.get('main','')])
        if not p.get('main') and cards[pid]:
            cover=cards[pid][0]
            title_pages[-1].append([cover['id'],cover['w'],cover['h']])
        c = p.get('ccf',{})
        paper_text.append(clean(' '.join(str(x or '') for x in [pid,p['alias'],p['title'],p['venue'],p['short'],p['year'],p['authors'],p['track'],p.get('doi'),p.get('keywords'),p.get('arxiv'),p.get('version_title'),p.get('description'),p.get('area'),p.get('tsScope'),p.get('focus'),p.get('version'),c.get('publishedIn'),c.get('name'),c.get('key'),note.get('event'),p['sourceType'],*p['tasks'],*[d['tasks'][k] for k in p['tasks']]])))
    fig_core = []
    fig_text = []
    for pid,p in raw.items():
        if p['count'] != len(cards[pid]):
            raise ValueError(pid)
        i = branches[pid]
        for g in cards[pid]:
            key = g['id']
            if not key.startswith(pid+'-') or not re.fullmatch(r'[\w.-]+',key):
                raise ValueError(key)
            selection = choices.get(key,{})
            t = g['topic']
            lay = g['layout'] if g['main'] else ''
            fl = (1 if selection else 0)+(2 if key in kits else 0)
            aspect = g['w']/max(g['h'],1)
            score = top.get(key,1000+int(not g['main'])*500+int(aspect<.53 or aspect>3.7)*300+(2026-p['year'])*4+int(abs(min(4,aspect)-1.65)*6))
            fig_core.append([key,i,g['num'],topics[t],g['marks'],layouts.index(lay),fl,score,g['w'],g['h']])
            view = selected(g,'page cap note form q target mentions metrics history horizon shared standalone methodRole methodBasis')
            if key in directions:
                view['compose']=directions[key]
            colors=palette(key)
            if colors:view['pal']=colors
            if key in kits:
                view['kit'] = kits[key]
            if g.get('supplement'):
                sup = d['supplements'][g['supplement']]
                view['supplement'] = selected(sup,'pdf pdfOffset version comment')
                if local and g['supplement'] in local:
                    view['supplement']['local'] = clean_path(local[g['supplement']])
            details[i//DETAIL_SIZE]['figures'][key] = view
            fields = [key, selection.get('no'), g['q'], g.get('form'), g.get('cap'), g.get('note'),
                      g.get('history'), g.get('horizon'), kits.get(key),
                      *(g.get('mentions') or []), *(g.get('metrics') or [])]
            text = clean(' '.join(str(x or '') for x in fields))
            fig_text.append('|'.join([text, *map(clean, g.get('keywords') or ())]))
    if len(fig_core)!=meta['figures'] or len({x[0] for x in fig_core})!=len(fig_core):
        raise ValueError('Figure index')
    art = {}
    for key,x in d.get('publicArt',{}).items():
        clean_path(x['path'])
        clean_path(x['mini'])
        if x['pid'] not in branches or not re.fullmatch(r'[\w.-]+',key):
            raise ValueError(key)
        art[key] = selected(x,'pid path mini media kind w h number cover pages')
        if x['media']=='author':
            art[key].update(selected(x,'caption topic marks credit'))
        info=selected(x,'url source caption credit alternate')
        if x['media']=='slides':
            info['inks']=[palette(f'{key}@{j}') for j in range(1,x['pages']+1)]
        else:
            info['pal']=palette(key)
        details[branches[x['pid']]//DETAIL_SIZE].setdefault('media',{})[key]=info
    first=[]
    main_text=[]
    rest=[]
    others=[]
    selection={'p':{},'f':{}}
    similar_path = DATA/'similar.json'
    series = read(similar_path) if similar_path.exists() else []
    families = {key:group[0] for group in series if len(group)>1 for key in group}
    for i,row in enumerate(fig_core):
        if row[5] or row[6]&1:
            first.append([*row,i])
            main_text.append(fig_text[i])
            if row[6]&1:
                selection['p'][row[1]]=paper_text[row[1]]
                selection['f'][row[0]]=fig_text[i]
        else:
            item = [row[0].split('-',1)[1],*row[1:]]
            if row[0] in families:
                item.append(families[row[0]])
            rest.append(item)
            others.append(i)
    others.sort(key=lambda j:fig_core[j][3])
    core = dict(pp=paper_core,ff=first,remaining=len(rest),methodOrder=d.get('methodOrder',{}),venues=venues,tasks=d['tasks'],top=d['topics'],layouts=d['layouts'],styles=marks,topics=tags,groups=layouts,domains=scopes,edition=edition,meta=meta,sizes=[DETAIL_SIZE,TEXT_SIZE,TITLE_SIZE],guideCount=len(d.get('guides',[])))
    if rest:send('gallery',rest)
    send('selected',selection)
    send('p',paper_text)
    send('methods',main_text)
    config['searchParts'] = SEARCH_PARTS
    config['hanLimit'] = HAN_LIMIT
    searchable = [s+('tsfm' if p[5] else '') for p,s in zip(paper_core,paper_text)]
    search_index(d,config['aliases'],searchable,fig_text,send)
    send('core',core)
    for part,objects in details.items():
        send('d/'+str(part),objects)
    for name,table,n in [('names',title_pages,TITLE_SIZE),('f',[fig_text[k]for k in others],TEXT_SIZE)]:
        for first in range(0,len(table),n):
            send(name+'/'+str(first//n),table[first:first+n])
    send('public',art)
    send('guides',d.get('guides',[]))
    send('venues',d.get('coverage',[]))
    send('kits',d.get('templates',[]))
    start = defaultdict(list)
    for v in fig_core:
        start[v[3]].append(v)
    ids = sorted(start,key=lambda i:(-d['topics'][tags[i]]['freq']['n'],-len(start[i]),i))
    covers = []
    used = set()
    for tid in ids[:3]:
        rows = sorted(start[tid],key=lambda r:r[7])
        sample = dict(key=tags[tid],label=d['topics'][tags[tid]]['label'],n=len({r[1]for r in rows}),count=len(rows),items=[])
        covers.append(sample)
        unique = {}
        for row in rows:
            unique.setdefault(row[1],row)
        for row in sorted(unique.values(),key=lambda r:r[1] in used)[:4]:
            p = paper_core[row[1]]
            label = d['layouts'][layouts[row[5]]]['label'] if row[5] else marks[row[4][0]]['label']
            sample['items'].append([row,p,venues[p[2]][1],label])
            used.add(row[1])
    config['previews'] = covers
    highlights = sorted((row for row in fig_core if row[6]&1),key=lambda row:row[7])
    forms = {g['id']:g['form'] for g in source if g['id'] in choices}
    config['forms'] = forms
    config['lead'] = [[row,paper_core[row[1]],venues[paper_core[row[1]][2]][1],forms[row[0]]]for row in highlights[:12] if row[5]]
    config['picked'] = [len(highlights),sum(bool(row[5]) for row in highlights)]
    if [v[0]for v in highlights]!=list(choices) or any(not row[5]for row in highlights[:config['picked'][1]]):
        raise ValueError('Unexpected highlight order')
    config['totals'] = [meta['articles'],meta['figures'],meta['mains'],meta['covered']]
    return core

def gallery_covers(groups, origin, dest):
    paths = {}
    for group in groups:
        for row, *_ in group['items']:
            key = row[0]
            if row[5] or row[6]&1 or key in paths:
                continue
            if not re.fullmatch(r'[a-zA-Z0-9_.-]+',key):
                raise ValueError(key)
            src = origin/'368'/(key+'.webp')
            if not src.is_file():
                continue
            if origin not in src.resolve().parents:
                raise ValueError('Invalid preview path')
            data = src.read_bytes()
            if data[:4]!=b'RIFF' or data[8:12]!=b'WEBP':
                raise ValueError(key)
            target = 'atlas/home-gallery/'+hashlib.sha256(data).hexdigest()[:24]+'.webp'
            atom(dest/target,data)
            paths[key] = target
    return paths

def preview_batches(lead, origin, dest):
    script = (WEB/'batch.js').read_text('utf8').strip()
    for start in range(0,min(9,len(lead)),3):
        items = {}
        for row, *_ in lead[start:start+3]:
            key = row[0]
            avif = origin/'avif'/(key+'.avif')
            data = (dest/'368'/(key+'.webp')).read_bytes()
            kind = 'webp'
            if avif.is_file() and origin in avif.resolve().parents and avif.stat().st_size < len(data):
                candidate = avif.read_bytes()
                if candidate[4:12] == b'ftypavif':
                    data, kind = candidate, 'avif'
            items[key] = 'data:image/'+kind+';base64,'+base64.b64encode(data).decode('ascii')
        yield '<script type="application/json">'+js(items)+'</script><script>'+script+'</script>'

def build(opts):
    dest = Path(opts.dest)
    static = dest/'atlas'
    local = read(opts.local) if opts.local else {}
    palfile=DATA/'palettes.json'
    aliases = [[clean(w) for w in s.split()] for s in read(DATA/'aliases.json')]
    palettes=read(palfile) if palfile.is_file() else {}
    palhash=hashlib.sha256(palfile.read_bytes()).hexdigest() if palettes else ''
    logo = ''.join(line.strip() for line in (WEB/'logo.svg').read_text('utf8').splitlines())
    favicon = 'data:image/svg+xml,' + quote(logo, safe='/:-.,')
    files = [WEB/'app.js', WEB/'style.css']
    digest = hashlib.sha256(b''.join(f.read_bytes() for f in files)).hexdigest()[:12]
    ui = 'atlas/ui-'+('next' if opts.preview else digest)
    for file in files:
        atom(dest/ui/file.name,file.read_bytes())
    preview_root = getattr(opts, 'previews', None)
    archive = Path(opts.media or opts.dest).resolve()
    if opts.img_prefix is None:
        public = Path(opts.ccf).resolve() == CATALOG and not opts.media and not opts.copy_media and not opts.link_media
        opts.img_prefix = OFFICIAL_MEDIA if public else ''
    if opts.img_prefix:
        opts.img_prefix = opts.img_prefix.rstrip('/') + '/'
        if opts.img_prefix.startswith('//') or not re.fullmatch(r'(?:https://[\w.:-]+/)?[\w./-]*',opts.img_prefix):
            raise ValueError('Image URL')
    raw_data = {'ccf': Path(opts.ccf)}
    routes={'ccf':'index.html' if opts.solo else opts.ccf_entry}
    for edition,src in raw_data.items():
        salt = js([local,opts.no_kit,palhash,(DATA/'directions.json').read_text('utf8'),Path(__file__).read_text('utf8'),aliases])
        series_path = DATA/'similar.json'
        extra = series_path.read_bytes() if series_path.is_file() else b''
        rev = hashlib.sha256(src.read_bytes()+salt.encode()+extra).hexdigest()[:12]
        location = 'atlas/'+edition+'-'+('next' if opts.preview else rev)
        entry = routes[edition]
        if not re.fullmatch(r'[a-zA-Z0-9_-]+\.html',entry):raise ValueError(entry)
        conf = dict(path=location,edition=edition,routes=routes,pictures=opts.img_prefix,ui=ui,downloads={},stamp=rev,aliases=aliases)
        d = read(src)
        print('Indexing', len(d['papers']), 'papers and', len(d['screening']), 'figures', flush=True)
        if opts.no_kit:d['templates'] = []
        index_source(d,dest/location,entry,edition,conf,local,palettes)
        if preview_root:
            origin = Path(preview_root).resolve()
            selected = {item['id'] for item in d['curated']}
            jobs = []
            digest = hashlib.sha256()
            for key in sorted({g['id'] for g in d['screening'] if g['main']} | selected):
                if not re.fullmatch(r'[a-zA-Z0-9_.-]+', key):
                    raise ValueError(key)
                for width in (('368', '580') if key in selected else ('368',)):
                    name = width + '/' + key + '.webp'
                    file = origin/name
                    if origin not in file.resolve().parents:
                        raise ValueError('Invalid preview path')
                    data = file.read_bytes()
                    if data[:4] != b'RIFF' or data[8:12] != b'WEBP':
                        raise ValueError(name)
                    digest.update(name.encode())
                    digest.update(data)
                    jobs.append((file, name))
            conf['preview'] = 'atlas/home-' + digest.hexdigest()[:12] + '/'
            for file, name in jobs:
                atom(dest/conf['preview']/name, file.read_bytes())
            conf['covers'] = gallery_covers(conf['previews'], origin, dest)
        label = RANGES[edition]
        if opts.with_indices:
            conf['downloads']['table'] = opts.index_prefix+'TSImage_index.zip'
        if opts.with_books:
            conf['downloads']['methods'] = opts.book_prefix+'TSImage_Methods.pdf'
            if not opts.solo:
                conf['downloads']['methodImages'] = opts.index_prefix+'TSImage_Methods.zip'
        kits = d.get('templates',[])
        if kits and not opts.no_kit:
            allkits = []
            hints = ['# 绘图模板','', '同名 CSV 提供模拟数据。修改数据后，用 Python 运行对应脚本。','','']
            for k in kits:
                folder = k['folder']
                stem = k['name']
                if not all(re.fullmatch(r'[A-Za-z0-9_-]+',s) for s in (folder,stem)):raise ValueError(stem)
                kitdir = SRC/'tools'/'templates'/folder
                if opts.media and (archive/'templates'/folder/(stem+'.py')).is_file():
                    kitdir = archive/'templates'/folder
                pairs = [(kitdir/(stem+'.'+e),stem+'.'+e) for e in ('png','py','csv','svg','pdf')]
                kitfile = static/'kits'/(stem+'.zip')
                pack(kitfile,pairs)
                atom(dest/'templates'/folder/(stem+'.png'),pairs[0][0].read_bytes())
                allkits.extend((p,folder+'/'+n) for p,n in pairs)
                hints.append('- '+k['title']+' · '+folder+'/'+stem+'.py · '+k['key'])
            allkits.append((('\n'.join(hints)+'\n').encode('utf8'),'README.md'))
            if not opts.preview or not (dest/location/'templates.zip').exists():pack(dest/location/'templates.zip',allkits)
            conf['downloads']['templates']=location+'/templates.zip'
        if opts.check_files or opts.copy_media or opts.link_media:
            for key in media_paths(d):
                source = archive/key
                if not source.resolve().is_relative_to(archive):
                    raise ValueError('Media outside --media: '+key)
                if not source.is_file() or source.stat().st_size==0:
                    raise FileNotFoundError(key)
                if opts.copy_media or opts.link_media:
                    stage_media(source,dest/key,opts.link_media)
        if opts.precompress:
            for folder in [dest/ui,dest/location]:
                for path in folder.rglob('*'):
                    if path.suffix in ('.js','.css'):
                        compress(path)
        doc = (WEB/'index.html').read_text('utf8')
        doc = doc.replace('@@FAVICON@@',favicon).replace('@@LOGO@@',logo.replace('<svg ','<svg aria-hidden="true" ',1))
        cover = ''
        if opts.img_prefix.startswith('https://') and d['curated']:
            url = opts.img_prefix+'figures/'+d['curated'][0]['id']+'.png'
            cover = '<meta property="og:image" content="'+inline_attr(url)+'">'
        doc = doc.replace('@@COVER@@',cover)
        doc = doc.replace('@@STYLE@@',(WEB/'style.css').read_text('utf8').strip())
        doc = doc.replace('@@START@@',(WEB/'first.js').read_text('utf8').strip())
        embedded = ''
        app = '<script defer src="'+ui+'/app.js"></script>'
        if preview_root:
            conf['embedded'] = True
            embedded = ''.join(preview_batches(conf['lead'], origin, dest/conf['preview']))
            code = (WEB/'app.js').read_text('utf8').strip()
            if '</script' in code.lower():
                raise ValueError('Invalid inline script')
            app = '<script id="ts-app">'+code+'</script>'
        doc = doc.replace('@@FIRST_IMAGES@@', embedded)
        doc = doc.replace('@@CORE@@', location+'/core.js').replace('@@APP@@', app)
        doc = doc.replace('@@CONFIG@@',js(conf)).replace('@@UI@@',ui).replace('@@TITLE@@',label)
        count = d['summary']['figures']
        doc = doc.replace('@@COUNT@@',f'{count:,}')
        atom(dest/entry,doc)
        if opts.precompress:
            compress(dest/entry)
        print('Open', (dest/entry).resolve(),flush=True)
    return routes

if __name__=='__main__':
    parser = argparse.ArgumentParser(description='Build TSImage as a static website. The default build uses the bundled catalog and loads images on demand from the public gallery.')
    parser.add_argument('--ccf', default=CATALOG, help='Path to an atlas.json or atlas.json.gz catalog')
    parser.add_argument('--dest', default='dist', help='Output directory (default: dist)')
    parser.add_argument('--local')
    parser.add_argument('--previews', help='Optional local WebP preview directories for method and featured figures')
    parser.add_argument('--media',help='Local media root for copying, linking or checking assets')
    parser.add_argument('--ccf-entry',default='index.html')
    parser.add_argument('--img-prefix',help='Image base URL or relative directory. Defaults to the public media host for the bundled catalog.')
    parser.add_argument('--index-prefix',default='../')
    parser.add_argument('--book-prefix',default='../output/pdf/')
    staging = parser.add_mutually_exclusive_group()
    staging.add_argument('--copy-media',action='store_true')
    staging.add_argument('--link-media',action='store_true')
    for opt in ('solo','preview','with-indices','with-books','check-files','no-kit','precompress'):
        parser.add_argument('--'+opt,action='store_true')
    options = parser.parse_args()
    if options.dest and Path(options.dest).resolve() == SRC:
        parser.error('Use a separate output directory, e.g. --dest dist')
    if options.copy_media or options.link_media or options.check_files:
        if not options.media:
            parser.error('Local media operations require --media')
    if options.media and (options.copy_media or options.link_media) and Path(options.media).resolve()==Path(options.dest).resolve():
        parser.error('--media and --dest must be separate directories')
    build(options)
