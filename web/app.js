'use strict'
;(() => {
const $ = (id) => document.getElementById(id)
const conf = JSON.parse($('config').textContent)
const html = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const number = n => n.toLocaleString('en-US')
const external = u => /^https?:\/\//i.test(u || '') ? u : ''
const unique = a => [...new Set(a)]
const words = s => (s || '').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,'')
const own = (o,k) => Object.prototype.hasOwnProperty.call(o,k)
const path = {
  pair:'M12 2v20M9 5H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h5M15 5h5a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-5',
  filter:'M3 6h5m4 0h9M3 18h9m4 0h5M10 4a2 2 0 1 0 .01 4A2 2 0 0 0 10 4M14 16a2 2 0 1 0 .01 4A2 2 0 0 0 14 16',
  right:'m9 5 7 7-7 7',left:'m15 5-7 7 7 7',close:'M5 5l14 14M19 5 5 19',down:'m6 9 6 6 6-6',
  share:'M12 15V3M7 8l5-5 5 5M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7',
  papers:'M5 3h10l4 4v14H5zM9 12h6M9 16h4M14 3v5h5',
  photo:'M3 4h18v16H3zM3 16l6-6 6 6 3-3 3 3M15 8a1 1 0 1 0 2 0 1 1 0 0 0-2 0',
  kit:'m8 4-6 8 6 8m8-16 6 8-6 8M14 4l-4 16',
  chart:'M4 19V9h3v10zM11 19V4h3v15zM18 19v-7h3v7z',
  download:'M12 3v12M7 10l5 5 5-5M4 16v4h16v-4',
  full:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',link:'M13 4h7v7M20 4 10 14M9 5H4v15h15v-5',
  zoom:'M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14M7 10h6m-3-3v6m5 2 6 6',
  check:'m4 12 5 5L20 6',min:'M5 12h14',plus:'M5 12h14M12 5v14',
  copy:'M8 8h12v13H8zM4 15V3h11'
}
const icon = name => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${path[name]}"/></svg>`
const btn = (op,label,ic='',value='',extra='') => `<button data-do="${op}" data-value="${html(value)}" ${extra}>${ic ? icon(ic) : ''}${html(label)}</button>`
const tool = (op,label,ic,value='',active=null) => btn(op,'',ic,value,`class="icon-btn" title="${html(label)}" aria-label="${html(label)}" ${active==null?'':`aria-pressed="${active}"`}`)
const link = (url,label,ic='link') => external(url) ? `<a href="${html(url)}" target="_blank" rel="noopener noreferrer">${html(label)}${ic?icon(ic):''}</a>` : ''
const download = (url,label) => url ? `<a download ${external(url)?'target="_blank" rel="noopener noreferrer"':''} href="${html(url)}">${icon('download')}${html(label)}</a>` : ''
const basket = new Set()
let toastTimer, inputsTimer, keyPending = false
const msg=$('message')
function toast(s) {
  clearTimeout(toastTimer)
  const host=dialog.open ? dialog : document.body
  if (msg.parentElement!==host) host.append(msg)
  msg.textContent=s
  msg.hidden=false
  toastTimer=setTimeout(()=>msg.hidden=true,2600)
}
const cache = new Map(), inbox = new Map()
window.atlasReceive = (key,obj) => inbox.set(key,obj)
function shard(key) {
  if (cache.has(key)) {
    const hit = cache.get(key)
    cache.delete(key)
    cache.set(key,hit)
    return hit
  }
  const job = new Promise((resolve,reject) => {
    const url=(key.startsWith('t/')?conf.tiles:conf.path)+'/'+key+'.js'
    const s = document.createElement('script')
    s.src = url
    s.async = true
    if (key==='core') s.fetchPriority=$('wall')?.dataset.seed==='picks'?'auto':'high'
    s.onerror=()=>{
      if (location.protocol==='file:' || key.startsWith('q/')) {
        s.remove()
        reject(new Error('读取失败 '+key))
        return
      }
      s.remove()
      const next=document.createElement('script')
      next.src=url
      next.onload=()=>{next.remove();s.onload()}
      next.onerror=()=>{next.remove();reject(new Error('读取失败 '+key))}
      setTimeout(()=>document.head.append(next),480+Math.random()*560)
    }
    s.onload = () => {
      s.remove()
      if (!inbox.has(key)) return reject(new Error('读取失败 '+key))
      const obj=inbox.get(key)
      inbox.delete(key)
      resolve(obj)
      if (/^[dt]\//.test(key)) {
        const prefix=key.slice(0,2)
        const list=[...cache.keys()].filter(k=>k.startsWith(prefix))
        const limit=prefix==='t/'?48:18
        if (list.length>limit) cache.delete(list[0])
      }
    }
    document.head.append(s)
  })
  cache.set(key,job)
  job.catch(()=>cache.delete(key))
  return job
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
if (location.protocol!=='file:' || external(conf.pictures)) {
  const queue=[]
  let jobs=0
  function retryThumbnails() {
    while (queue.length && jobs<3) {
      const [im,src]=queue.shift()
      if (!im.isConnected || im.src!==src || im.naturalWidth) continue
      jobs++
      im.src=src
      im.decode().catch(()=>{}).finally(()=>{jobs--;retryThumbnails()})
    }
  }
  document.addEventListener('error',event=>{
    const im=event.target
    if (!(im instanceof HTMLImageElement) || !im.src || im.dataset.retried || im.classList.contains('original')) return
    if (im.dataset.backup) {
      im.src=im.dataset.backup
      delete im.dataset.backup
      return
    }
    const key=im.closest('[data-key]')?.dataset.key
    const cover=conf.covers?.[key]
    if (key && /^[a-zA-Z0-9_.-]+$/.test(key) && ((conf.preview && im.src.includes('/'+conf.preview)) || (cover && im.src.endsWith('/'+cover)))) {
      im.removeAttribute('srcset')
      im.src=conf.pictures+'thumbs/'+key+'.webp'
      return
    }
    const src=im.src
    im.dataset.retried='1'
    setTimeout(()=>{
      if (!im.isConnected || im.src!==src) return
      queue.push([im,src])
      retryThumbnails()
    },450+Math.random()*580)
  },true)
}
const coreJob = shard('core')
const listViews = new Set(['gallery','frequency','guides'])
let seedWall=false, holdGrid=false
async function expandIndex() {
  if (!db.remaining) return
  const rest=await shard('gallery')
  if (!db.remaining) return
  if (rest.length!==db.remaining) throw Error('索引缺失')
  const filled=new Array(db.ff.length+rest.length)
  for (const r of db.ff) filled[r.fi]=r
  let next=0
  for (let i=0;i<filled.length;i++) if (!filled[i]) {
    const r=rest[next++]
    if (conf.tiles) r.tile=next-1
    r[0]=db.pp[r[1]][0]+'-'+r[0]
    r.fi=i
    fIndex.set(r[0],r)
    filled[i]=r
  }
  rest.slice().sort((a,b)=>a[3]-b[3]).forEach((r,i)=>r.captionIndex=i)
  db.ff=filled
  db.remaining=0
  ranked=filled.slice().sort((a,b)=>a[7]-b[7])
  cache.delete('gallery')
}
const content = $('content'), dialog = $('viewer'), find = $('find')
const views = ['gallery','methods','frequency','papers','picks','posters','slides','public','templates','coverage','guides']
const empty = {view:'gallery',sort:'high',axis:'topic',q:'',task:'',venue:'',type:'',year:'',topic:'',mark:'',layout:'',scope:'',ts:'',pick:'',exclude:'',unique:'',status:'',artkind:'',pg:''}
const routes = {bookmarks:'picks',saved:'picks',wall:'gallery',main:'methods',rank:'frequency',poster:'posters',ppt:'slides',about:'coverage',kits:'templates',art:'public'}
let db, state, run=0, detailRun=0, showing='', lastBase='', rowsNow=[], imageOrder=[], shown=0, artRows=null
let groupsNow=[], taskKeys=[], mainKeys=[], ranked=[], methodsRanked=[], yrKeys=[], previewed=0
const pIndex = new Map(), fIndex = new Map(), pubByPid = new Map(), offsets = []
const paperAt = r => db.pp[r[1]]
const pub = r => r.art || null
const supplements = ['posters','slides','public']
const isMedia = v => supplements.includes(v)
const isPresentation = r => r?.art?.media==='slides'
const material = r => r?.art?.media==='slides'?'slides':r?.art?.media==='poster'?'posters':'public'
const isAuthor = r => pub(r) && material(r)==='public'
const itemTitle = r => isPresentation(r) ? 'PPT · '+r.art.pages+' 页' : pub(r) && !isAuthor(r) ? 'Poster' : ''
const field = r => pub(r) ? r.art.topic : db.topics[r[3]]
const layout = r => db.groups[r[5]]
const form = r => db.styles[r[4][0]].label
const venue = p => db.venues[p[2]][1]
const desc = p => venue(p)+' '+p[3]
const cite = r => itemTitle(r) || (pub(r) ? r.art.kind+(r.art.number ? ' · '+figNo(r.art.number) : '') : figNo(r[2]))
const figNo = n => /^T\d+$/.test(n) ? 'Table '+n.slice(1) : /^\d+|^[a-z]\.?\d+/i.test(n) ? 'Fig. '+n : String(n || '')
const artRoot=conf.staticArt?'':conf.pictures
const thumbnail = r => pub(r) ? artRoot+r.art.mini : conf.pictures+'thumbs/'+r[0]+'.webp'
const preview = r => conf.covers?.[r[0]] || (conf.preview && !pub(r) && (r[5] || (r[6]&1)) ? conf.preview+'368/'+r[0]+'.webp' : thumbnail(r))
const full = r => !pub(r) && conf.originals && ((r[6]&1) || (conf.originals==='methods' && r[5]))
  ? 'original/'+r[0]+'.png' : pub(r) ? artRoot+r.art.path : conf.pictures+'figures/'+r[0]+'.png'
const slideUrl=(r,n)=>artRoot+r.art.path.replace(/-\d{3}\.webp$/,'-'+String(n).padStart(3,'0')+'.webp')
const tasksOf = p => taskKeys.filter((k,i)=>p[4] & 1<<i)
const allFigures = i => db.ff.slice(offsets[i],offsets[i]+db.pp[i][6])
const detail = i => shard('d/'+Math.floor(i/db.sizes[0]))
const record = async i => (await detail(i)).papers[db.pp[i][0]]
const aliases = conf.aliases
function readHash() {
  const [route,query=''] = location.hash.slice(1).split('?')
  const q = new URLSearchParams(query), st = {...empty}
  st.view = !route || route==='analysis' ? 'picks' : views.includes(route) ? route : own(routes,route) ? routes[route] : 'gallery'
  for (const k in st) if (k!=='view' && q.has(k)) st[k]=q.get(k).slice(0,180)
  if (st.view==='templates' && !conf.downloads.templates) st.view='gallery'
  if (st.pick && st.view==='gallery') {st.view='picks';st.pick=''}
  if (st.sort==='mixed') st.sort='mix'
  if (q.has('tsScope')) st.scope=q.get('tsScope')
  if (q.get('access')==='仅题录') st.status='missing'
  if (route==='wall' || q.get('mode')==='wall') st.sort='mix'
  if (!['low','mix','high'].includes(st.sort)) st.sort='high'
  if (!['topic','mark','layout'].includes(st.axis)) st.axis='topic'
  if (st.view==='methods') {
    st.exclude=''
    if (!q.has('sort')) st.sort='mix'
  }
  if (st.view==='frequency' && st.sort==='mix') st.sort='high'
  if (/^[1-9]\d{0,4}$/.test(st.pg)===false) st.pg=''
  const focus = q.get('fig') || (q.get('paper') ? 'p/'+q.get('paper') : '')
  return [st,focus || (/^(?:p\/|paper\/)/.test(route) ? route.replace('paper/','p/') : /[-.]/.test(route) ? route : '')]
}
function hash(st,focus='',page=0) {
  const q = new URLSearchParams()
  for (const k in empty) if (k!=='view' && st[k] && st[k]!==((k==='sort' && st.view==='methods')?'mix':empty[k])) q.set(k,st[k])
  if (focus) q.set(focus.startsWith('p/')?'paper':'fig',focus.replace(/^p\//,''))
  const number=page
  if (number) q.set('slide',number)
  return '#'+st.view+(q.size?'?'+q:'')
}
function setAddress(url,replace=false,overlay=false) {
  try { history[replace?'replaceState':'pushState']({overlay},'',url); return true }
  catch { location.hash = url; return false }
}
async function getArt() {
  if (artRows) return artRows
  const data = await shard('public')
  if (artRows) return artRows
  artRows = Object.entries(data).filter(([,x])=>pIndex.has(x.pid)).map(([key,x],i) => {
    const r = [key,pIndex.get(x.pid),x.number,db.topics.indexOf(x.topic),x.marks||'',0,0,i,x.w,x.h]
    r.art=x
    fIndex.set(key,r)
    if (!pubByPid.has(x.pid)) pubByPid.set(x.pid,[])
    pubByPid.get(x.pid).push(r)
    return r
  })
  return artRows
}

function options(list,selected,placeholder) {
  return `<option value="">${html(placeholder)}</option>` + list.map(([k,v])=>`<option value="${html(k)}" ${String(k)===selected?'selected':''}>${html(v)}</option>`).join('')
}
const labeled = data => Object.entries(data).map(([k,v])=>[k,v.label])
const marked = (node,on) => node.setAttribute('aria-pressed',String(!!on))
const action = key => document.querySelector('[data-do="'+key+'"]')
const activeKeys = () => Object.keys(empty).filter(k=>!['view','sort','axis','pg'].includes(k) && state[k])
function fillFilters() {
  const paper=state.view==='papers',art=state.view==='public',deck=['slides','posters'].includes(state.view)
  const years=unique(db.pp.map(p=>p[3])).sort().reverse()
  const checks=paper||art||deck||state.view==='frequency'?[]:state.view==='methods'?[['unique','每篇只看一张']]:state.view==='picks'?[['exclude','隐藏方法主图']]:[['unique','每篇只看一张'],['exclude','隐藏方法主图']]
  const widgets = [
    ['task','任务',Object.entries(db.tasks).filter(([k])=>k!=='tsfm')],
    ['venue','会刊',db.venues.map(([long,s])=>[long,s])],
    ['year','年份',years.map(y=>[y,y])],
    ['type','来源',unique(db.venues.map(v=>v[2])).map(k=>[k,k])],
    ...(paper ? [['status','论文状态',[['fig','有论文图'],['main','有方法主图'],['extra','有补充资料'],['missing','仅题录']]]] : deck?[]:[
      ['topic','展示内容',labeled(db.top).filter(([k])=>db.top[k].freq.n).sort((a,b)=>db.top[b[0]].freq.n-db.top[a[0]].freq.n)],
      ['mark','图形',labeled(db.styles)],
      ...(art ? [['artkind','配图来源',unique((artRows||[]).filter(isAuthor).map(r=>r.art.kind)).map(k=>[k,k])]] : [['layout','主图构图',labeled(db.layouts)]])
    ]),
    ['scope','TSFM 方向',db.domains.map(k=>[k,k])]
  ]
  $('filters').innerHTML =
    `<div class="panel-title">筛选${tool('filter','关闭筛选','close')}</div><div class="facets">`+
    widgets.map(([k,v,values])=>`<label>${v}<select name="${k}">${options(values,state[k],'全部')}</select></label>`).join('')+
    `</div><div class="checks">${checks.map(([k,v])=>`<label><input type="checkbox" name="${k}" ${state[k]?'checked':''}>${v}</label>`).join('')}</div><div class="row end">${btn('clear-panel','重置')}${btn('apply','应用筛选','','','class="primary"')}</div>`
}
function menu() {
  const links = [['papers','论文索引','papers'],['public','作者配图','photo'],['templates','绘图模板','kit'],['coverage','会刊统计','chart']]
  const names = {table:'数据索引',methods:'方法主图册',methodImages:'主图原图包',templates:'模板合集'}
  const files = Object.entries(conf.downloads).map(([k,v])=>download(v,names[k])).join('')
  const pages = links.filter(([k])=>(k!=='public'||db.meta.extraCount) && (k!=='templates'||conf.downloads.templates))
  $('more').innerHTML = pages.map(([k,l,ic])=>`<a href="#${k}">${icon(ic)}${l}</a>`).join('') +
    '<a href="https://github.com/MiniAvatar/TSImage" target="_blank" rel="noopener noreferrer">'+icon('link')+'GitHub 源码</a>' +
    (files?'<hr>'+files:'')
}
function header() {
  const v = state.view, methods = v==='methods', freq=v==='frequency'
  const grid = isMedia(v)||['methods','gallery','frequency','picks','papers'].includes(v)
  $('bar').dataset.view=v
  $('views').querySelector('[href="#posters"]').hidden=!db.meta.posterCount
  $('views').querySelector('[href="#slides"]').hidden=!db.meta.slideCount
  $('bar').hidden=!grid
  $('sort').hidden = !['methods','gallery','frequency'].includes(v) || (!freq && Boolean(state.q || (methods ? state.layout : state.topic)))
  document.querySelectorAll('[data-sort]').forEach(b=>{
    if (b.dataset.sort==='mix') {
      b.textContent=methods?'全部':'混合'
      b.title=methods?'连续浏览全部方法主图':'跨类别浏览所有图'
    }
    marked(b,b.dataset.sort===state.sort)
    b.hidden = freq && b.dataset.sort==='mix'
  })
  $('axis').innerHTML = freq ? `<select aria-label="统计维度" id="stat-axis">${[['topic','展示内容'],['mark','图形'],['layout','主图构图']].map(([k,l])=>`<option value="${k}" ${k===state.axis?'selected':''}>${l}</option>`).join('')}</select>` : ''
  $('axis').hidden=!freq
  $('illustrations').hidden=!isMedia(v)
  $('illustrations').href=hash({...empty,view:'public',q:state.q,task:state.task,venue:state.venue,year:state.year,ts:state.ts,scope:state.scope})
  $('illustrations').classList.toggle('here',v==='public')
  marked(action('ts'),state.ts || state.scope)
  document.querySelectorAll('#views a').forEach(a=>{
    if (a.hash==='#'+v) a.setAttribute('aria-current','page')
    else a.removeAttribute('aria-current')
  })
  const count=activeKeys().filter(k=>!['ts','pick','q'].includes(k)).length
  $('filter-toggle').innerHTML = icon('filter')+'筛选'+(count?`<strong>${count}</strong>`:'')
  marked($('filter-toggle'),count)
  $('reset').hidden=!activeKeys().length
  find.placeholder = innerWidth<360?'搜索…':v==='papers'||isMedia(v)?'搜论文、作者、会刊…':conf.hasCaptions?'搜模型、论文、图注…':'搜模型、论文、数据集…'
  if (!keyPending && (document.activeElement!==find || find.value.trim()!==state.q)) find.value=state.q
}
function panels(target='') {
  for (const [name,b] of [['more','menu-toggle'],['filters','filter-toggle']]) {
    $(name).hidden=target!==name
    $(b).setAttribute('aria-expanded',String(name===target))
  }
  if (target==='filters') {
    fillFilters()
    if (!mobile.matches) $('filters').querySelector('select')?.focus({preventScroll:true})
  } else if (target==='more') $('more').querySelector('a')?.focus({preventScroll:true})
}
function facets() {
  const s=state, t=s.task?taskKeys.indexOf(s.task):-1, v=s.venue?db.venues.findIndex(([k])=>k===s.venue):-1
  const take = new Uint8Array(db.pp.length)
  for (let i=0;i<take.length;i++) {
    const p=db.pp[i]
    if (s.ts && !p[5] || s.scope && db.domains[p[5]-1]!==s.scope || t>=0 && !(p[4]&1<<t) || v>=0 && p[2]!==v || s.type && db.venues[p[2]][2]!==s.type || s.year && +s.year!==p[3]) continue
    if (s.status==='missing' && (p[6] || p[7]&2 || p[7]&1) || s.status==='fig' && !p[6] || s.status==='extra' && !(p[7]&2) || s.status==='main' && !mainKeys[i]) continue
    take[i]=1
  }
  return take
}
const aliasMap = new Map()
for (const group of aliases) for (const w of group) aliasMap.set(w,unique([...(aliasMap.get(w)||[]),...group]))
function termsOf(q) {
  const raw=q.trim().split(/[\s,，]+/).map(words).filter(Boolean), out=[]
  for (let i=0;i<raw.length;i++) {
    const pair=i+1<raw.length ? raw[i]+raw[i+1] : ''
    if (pair && aliasMap.has(pair)) { out.push(aliasMap.get(pair)); i++ }
    else out.push(aliasMap.get(raw[i]) || [raw[i]])
  }
  return out
}
const miss = (text,group) => !group.some(w=>text.includes(w))
function hitSet(gaps) {
  let pos=0
  const ids=new Set()
  for (const n of gaps) ids.add(pos+=n)
  return ids
}
function textCached(rows) {
  if (!cache.has('p')) return false
  if (state.view==='papers' || isMedia(state.view)) return true
  return rows.every(r=>cache.has(r.methodIndex!=null?'methods':'f/'+Math.floor(r.captionIndex/db.sizes[1])))
}
async function indexed(parts,prime=false) {
  if (!conf.searchParts || !parts.length || parts.length>3 || parts.some(g=>g.length===1 && g[0].length>48)) return null
  const keys=parts.map(g=>g.join('+'))
  const lookups=keys.map(async key=>{
    let part=0
    for (const ch of [...key].slice(0,6)) part=(part*131+ch.codePointAt(0))%conf.searchParts
    const bucket=await shard('q/'+part)
    const data=bucket['-'+key]
    if (data) return data
    if (key.length<=conf.hanLimit && /^[\u4e00-\u9fff]+$/u.test(key)) return [[],[]]
    throw new Error('需要检索原文')
  })
  const rows=await Promise.all(lookups).catch(()=>null)
  if (prime || !rows || rows.some(x=>!x)) return null
  return new Map(parts.map((g,i)=>[g,rows[i].map(hitSet)]))
}
const cell = (data,i,size) => data.get(Math.floor(i/size))[i%size]
async function chunks(slot,ids,n,request) {
  const parts=unique(ids.map(i=>Math.floor(i/n))), rows=new Map()
  for (let start=0;start<parts.length;start+=4) {
    if (request!=null && request!==run) break
    await Promise.all(parts.slice(start,start+4).map(async i=>rows.set(i,await shard(slot+'/'+i))))
  }
  return rows
}
const isRunning = n => run===n
const yieldUI = () => new Promise(ok=>setTimeout(ok,0))
const materialLabel=r=>isPresentation(r)?'幻灯片报告slides':pub(r)&&!isAuthor(r)?'海报poster':''
function labelWords(r) {
  return words([field(r),db.top[field(r)]?.label,db.top[field(r)]?.category,db.layouts[layout(r)]?.label,...[...r[4]].map(m=>db.styles[m].label),cite(r),materialLabel(r),r[5]?'方法主图':'',paperAt(r)[5]?'TSFM':''].join(' '))
}
async function search(rows,n,justPapers=false) {
  const q = state.q, parts = termsOf(q)
  if (!parts.length || !rows.length) return rows
  $('result').textContent='检索中…'
  const paperids = justPapers ? rows : unique(rows.map(r=>r[1]))
  const figSize=db.sizes[1]
  const selected=state.view==='picks' ? await shard('selected') : null
  const fast=selected || textCached(rows)?null:await indexed(parts)
  if (!isRunning(n)) return []
  const lookup=fast?null:(selected?.p ?? await shard('p'))
  if (!isRunning(n)) return []
  const needed=new Map(),rank=new Uint8Array(db.pp.length),target=words(q)
  let deadline=performance.now()+9
  for (const i of paperids) {
    const p=db.pp[i], text=lookup && lookup[i]+(p[5]?'tsfm':'')
    const left=parts.filter(g=>fast ? !fast.get(g)[0].has(i) : miss(text,g))
    needed.set(i,left)
    const name=words(p[1])
    rank[i]=words(p[0])===target||name===target?0:name.startsWith(target)?1:name.includes(target)?2:left.length?4:3
    if (performance.now()>deadline) {
      await yieldUI()
      if (!isRunning(n)) return []
      deadline=performance.now()+9
    }
  }
  if (justPapers) return rows.filter(i=>!needed.get(i).length).sort((a,b)=>rank[a]-rank[b]||db.pp[b][3]-db.pp[a][3])
  const unresolved=selected || fast ? [] : rows.filter(r=>!pub(r) && needed.get(r[1]).length)
  const textIds=unresolved.filter(r=>r.captionIndex!=null).map(r=>r.captionIndex)
  const [mainText,captions]=await Promise.all([
    unresolved.some(r=>r.methodIndex!=null) ? shard('methods') : null,
    chunks('f',textIds,figSize,n)
  ])
  if (!isRunning(n)) return []
  const hits=[]
  for (const r of rows) {
    const left=needed.get(r[1])
    if (left.length) {
      let text
      if (pub(r)) text=words([r[0],r.art.caption,r.art.credit,r.art.kind].join(' '))
      else if (selected) text=selected.f[r[0]]
      else if (!fast) text=r.methodIndex!=null ? mainText[r.methodIndex] : cell(captions,r.captionIndex,figSize)
      const missing=g=>text==null ? !fast.get(g)[1].has(r.fi) : miss(text,g)
      if (!left.some(g=>missing(g) && miss(r.labels ??= labelWords(r),g))) hits.push(r)
    } else hits.push(r)
    if (performance.now()>deadline) {
      await yieldUI()
      if (!isRunning(n)) return []
      deadline=performance.now()+9
    }
  }
  return hits.sort((a,b)=>rank[a[1]]-rank[b[1]] || a[7]-b[7])
}
function organize(rows,axis,ascending) {
  const names=axis==='layout'?db.layouts:axis==='mark'?db.styles:db.top
  const dict=new Map(Object.keys(names).map((key,i)=>[key,{key,i,label:names[key].label,rows:[],papers:new Set(),years:yrKeys.map(()=>0),items:[],axis}]))
  for (const r of rows) {
    const keys=axis==='layout' ? [layout(r)] : axis==='mark' ? r[4] : [field(r)]
    for (const key of keys) {
      const g=dict.get(key)
      if (!g) continue
      g.rows.push(r)
      if (!g.papers.has(r[1])) {
        g.papers.add(r[1])
        const pos=yrKeys.indexOf(paperAt(r)[3])
        if (pos>=0) g.years[pos]++
      }
    }
  }
  const groups=[...dict.values()].filter(g=>g.rows.length).map(g=>{
    g.n=g.papers.size
    g.count=g.rows.length
    g.papers=null
    return g
  }).sort((a,b)=>(ascending?1:-1)*(a.n-b.n || a.count-b.count) || a.i-b.i)
  const used=new Set()
  for (const g of groups) {
    const repeat=[], seen=new Set()
    for (const r of g.rows) {
      if (seen.has(r[1])) continue
      seen.add(r[1])
      if (!used.has(r[1])) g.items.push(r)
      else if (repeat.length<4) repeat.push(r)
      if (g.items.length===4) break
    }
    g.items.push(...repeat.slice(0,4-g.items.length))
    for (const r of g.items) used.add(r[1])
  }
  return groups
}
function mix(rows,methods) {
  const buckets=new Map()
  for (const r of rows) {
    const group=methods?r[5]:r[3]
    if (!buckets.has(group)) buckets.set(group,[])
    buckets.get(group).push(r)
  }
  const out=[]
  let cycle=[...buckets.values()]
  for (let i=0;cycle.length;i++) {
    for (const a of cycle) out.push(a[i])
    cycle=cycle.filter(a=>a.length>i+1)
  }
  return out
}
function methodGrid(rows) {
  const chosen=rows.filter(r=>r[6]&1)
  const other=mix(rows.filter(r=>!(r[6]&1)),true)
  const out=[]
  for (let i=0;i<other.length || i<chosen.length*2;i+=6) {
    out.push(...other.slice(i,i+6),...chosen.slice(i/2,i/2+3))
  }
  return out
}
let imgObserver, moreObserver
const mobile = matchMedia('(max-width: 650px)')
const tablet = matchMedia('(max-width: 1030px)')
const cols = () => mobile.matches ? 2 : tablet.matches ? 3 : 4
function thumb(r,alt,eager=false) {
  eager=eager && (!holdGrid || dialog.open)
  const packed=Number.isInteger(r.tile) && !conf.covers?.[r[0]]
  const lazy=eager&&!packed?'src':'data-src'
  const tile=packed?` data-tile="${r.tile}" data-id="${html(r[0])}"${eager?' data-now':''}`:''
  return `<img ${lazy}="${html(preview(r))}"${tile} width="${r[8]}" height="${r[9]}" decoding="async" loading="${eager?'eager':'lazy'}" ${eager?'fetchpriority="high"':''} alt="${html(alt)}">`
}
const dwell=new WeakMap()
async function activateThumb(im) {
  const fallback=im.dataset.src
  if (!fallback || !im.isConnected) return
  im.removeAttribute('data-src')
  if (im.hasAttribute('data-tile')) {
    const ix=Number(im.dataset.tile)
    try {
      const data=await shard('t/'+Math.floor(ix/4))
      const tile=data[ix%4]
      if (tile?.[0]===im.dataset.id && tile[1] && im.isConnected) {
        im.dataset.backup=fallback
        im.src='data:image/webp;base64,'+tile[1]
        return
      }
    } catch {}
  }
  if (im.isConnected) im.src=fallback
}
function observeImages(part=content) {
  if (holdGrid && !dialog.contains(part)) return
  if (!imgObserver && 'IntersectionObserver' in window) {
    imgObserver=new IntersectionObserver(changes=>{
      for (const item of changes) {
        const im=item.target
        if (!item.isIntersecting || !im.isConnected) {
          clearTimeout(dwell.get(im))
          dwell.delete(im)
          continue
        }
        if (!im.dataset.src || dwell.has(im)) continue
        const ticket=setTimeout(()=>{
          dwell.delete(im)
          if (!im.isConnected || !im.dataset.src || holdGrid && !dialog.contains(im)) return
          imgObserver.unobserve(im)
          activateThumb(im)
        },80)
        dwell.set(im,ticket)
      }
    },{rootMargin:'160px 0px'})
  }
  for (const im of part.querySelectorAll('img[data-src]')) {
    if (imgObserver && !im.hasAttribute('data-now')) imgObserver.observe(im)
    else activateThumb(im)
  }
}
function tools(key) {
  return isPresentation(fIndex.get(key))?'':tool('compare',basket.has(key)?'移出对比':'加入对比','pair',key,basket.has(key))
}
const siblings=new Map()
function foldSimilar(rows) {
  const matches=new Map()
  for (const row of rows) {
    const key=row[10]
    if (!key) continue
    if (!matches.has(key)) matches.set(key,[])
    matches.get(key).push(row)
  }
  if (!matches.size) return rows
  const result=[]
  for (const row of rows) {
    const key=row[10]
    if (!key) {result.push(row);continue}
    const group=matches.get(key)
    if (!group) continue
    matches.delete(key)
    const lead=group.find(r=>r[0]===key)||row
    result.push(lead)
    if (group.length>1) siblings.set(lead[0],group.filter(r=>r!==lead).sort((a,b)=>a.fi-b.fi))
  }
  return result
}
function similarControl(key) {
  const group=siblings.get(key)
  if (!group) return ''
  return btn('similar','同篇 +'+group.length,'',key,`class="similar" aria-expanded="false" aria-label="展开同篇的 ${group.length} 张相似图" title="展开同篇相似图"`)
}
function toggleSimilar(key) {
  const rows=siblings.get(key)
  const wall=$('wall')
  if (!rows || !wall) return
  const button=wall.querySelector(`button.similar[data-value="${CSS.escape(key)}"]`)
  if (!button) return
  const open=button.getAttribute('aria-expanded')!=='true'
  const lead=button.closest('.card')
  const index=imageOrder.findIndex(r=>r[0]===key)
  if (index<0) return
  if (open) {
    lead.insertAdjacentHTML('afterend',rows.map(r=>card(r)).join(''))
    let el=lead
    for (const row of rows) {
      el=el.nextElementSibling
      el.dataset.sibling=key
      observeImages(el)
    }
    imageOrder.splice(index+1,0,...rows)
  } else {
    for (const el of wall.querySelectorAll(`[data-sibling="${CSS.escape(key)}"]`)) {
      imgObserver?.unobserve(el.querySelector('img'))
      el.remove()
    }
    imageOrder.splice(index+1,rows.length)
  }
  button.setAttribute('aria-expanded',String(open))
  button.textContent=open?'收起':'同篇 +'+rows.length
  button.title=(open?'收起':'展开')+'同篇相似图'
  button.setAttribute('aria-label',button.title)
  const hidden=[...siblings.values()].reduce((sum,rows)=>sum+rows.length,0)-wall.querySelectorAll('[data-sibling]').length
  const label=$('result')
  label.textContent=label.textContent.replace(/ · 折叠 [\d,]+ 张$/,'')+(hidden?' · 折叠 '+number(hidden)+' 张':'')
  const phone=content.querySelector('.phone-stat')
  if (phone?.firstChild?.nodeType===Node.TEXT_NODE) phone.firstChild.nodeValue=label.textContent
}
function card(row,eager=false,section='',pre=null) {
  const key=row[0],p=pre?pre[1]:paperAt(row)
  const ss=pre ? pre[2]+' '+p[3] : desc(p)
  const label=pre ? pre[3] : section==='picks' ? conf.forms[key] : !section && state.view==='methods' && row[5] ? db.layouts[layout(row)].label : section==='topic' ? (row[5]?db.layouts[layout(row)].label:form(row)) : pub(row) ? row.art.kind : db.top[field(row)]?.label || ''
  const alt=p[1]+' · '+label+' · '+cite(row)
  return `<article class="card" data-key="${html(key)}">
    <a class="picture" href="${html(hash(state,key))}" data-fig="${html(key)}" aria-label="${html(alt)}">${thumb(row,alt,eager)}</a>
    <div class="byline">
      <div class="meta"><div class="name"><a href="${html(hash(state,'p/'+p[0]))}" data-paper="${html(p[0])}" title="${html(p[1])}">${html(p[1])}</a>${similarControl(key)}</div>
        <div class="small">${html(ss)}<i>·</i>${html(cite(row))}${pub(row)?'':`<span><i>·</i>${html(label)}</span>`}</div></div>
      <div class="card-tools">${tools(key)}</div>
    </div>
  </article>`
}
function section(g,i,peak,pre=false) {
  const type=g.axis||'topic'
  const dest=groupLink(type,g.key)
  const data=g.items.slice(0,cols())
  const fresh=(state.unique?g.n:g.count)>data.length
  return `<section class="bucket" data-group="${html(g.key)}"><div class="bucket-h">
    <a class="bucket-name" href="${html(dest)}">
      <span class="rank">${String(i+1).padStart(2,'0')}</span>
      <h2>${html(g.label)}</h2><span class="howmany">${number(g.n)} 篇<span> · ${number(g.count)} 图</span></span>
      <b class="meter" aria-hidden="true"><b style="width:${100*g.n/peak}%"></b></b>
    </a>
    ${fresh?`<a class="expand" href="${html(dest)}">查看全部${icon('right')}</a>`:''}
  </div><div class="grid">${data.map(row=>pre?card(row[0],i===0,type,row):card(row,i===0,type)).join('')}</div></section>`
}
function groupLink(axis,key) {
  return hash({...state,view:axis==='layout'?'methods':'gallery',[axis]:key,sort:axis==='mark'?'mix':state.sort,pg:''})
}
function pickHeading(first,count,other) {
  const title=first?'方法主图':'实验与分析'
  const target=first?'pick-analysis':'pick-methods'
  const jump=other?btn('pick-jump',(first?'实验与分析 ':'方法主图 ')+other,'down',target):''
  return `<div id="${first?'pick-methods':'pick-analysis'}" class="pick-label" tabindex="-1"><h2>${title}</h2><span>${count} 张</span>${jump}</div>`
}
function pickWall(list,head) {
  const middle=list.findIndex(r=>!r[5])
  const first=middle<0?list.length:middle
  const second=list.length-first
  const items=list.map((r,i)=>{
    const heading=i===first?pickHeading(false,second,first):i===0?pickHeading(true,first,second):''
    return heading+card(r,i<cols(),'picks')
  })
  imageOrder=list
  shown=list.length
  restoreCount=0
  const wall=$('wall')
  const lead=seedWall && !head && wall ? [...wall.querySelectorAll('.card')] : []
  if (wall) delete wall.dataset.seed
  if (lead.length && lead.every((c,i)=>c.dataset.key===list[i]?.[0])) {
    wall.insertAdjacentHTML('beforeend',items.slice(lead.length).join(''))
    wall.insertAdjacentHTML('afterend','<div id="edge"></div>')
  } else {
    content.innerHTML=head+`<div id="wall" class="grid">${items.join('')}</div><div id="edge"></div>`
  }
  seedWall=false
  observeImages()
  if (location.hash==='#analysis') $('pick-analysis')?.scrollIntoView()
}
function paintFirst() {
  if (lastBase==='#picks' && !showing && conf.lead?.length) {
    seedWall=true
    if ($('wall')?.dataset.seed==='picks') {
      for (const im of content.querySelectorAll('img[src]')) {
        if (im.complete && !im.naturalWidth) im.dispatchEvent(new Event('error'))
      }
      observeImages()
      return
    }
    const [n,m]=conf.picked
    const tiles=conf.lead.map((r,i)=>card(r[0],i<cols(),'picks',r)).join('')
    content.dataset.view='picks'
    $('bar').dataset.view='picks'
    $('sort').hidden=true
    $('views').querySelector('[href="#picks"]').setAttribute('aria-current','page')
    $('result').textContent=number(n)+' 篇 · '+number(n)+' 图'
    content.innerHTML=`<div id="wall" class="grid">${pickHeading(true,m,n-m)}${tiles}</div>`
    observeImages()
    performance.mark('atlas-first')
    return
  }
  const a=conf.previews
  if (lastBase!=='#gallery' || showing || !a.length) return
  content.innerHTML=`<div id="clusters" class="clusters">${a.map((g,i)=>section(g,i,a[0].n,true)).join('')}</div><div id="edge"></div>`
  previewed=a.length
  observeImages()
  performance.mark('atlas-first')
}
function pageHead(name,links='',small='') {
  return `<div class="heading"><h1>${html(name)}</h1>${small?`<span class="small">${html(small)}</span>`:''}<div class="row">${links}</div></div>`
}
function activeBar() {
  const s=state
  const label={year:s.year,venue:db.venues.find(v=>v[0]===s.venue)?.[1],task:db.tasks[s.task],type:s.type,scope:s.scope,topic:db.top[s.topic]?.label,mark:db.styles[s.mark]?.label,layout:db.layouts[s.layout]?.label,unique:'每篇一张',exclude:'隐藏主图',status:({missing:'仅题录',extra:'有补充资料',main:'有主图',fig:'有图'})[s.status],artkind:s.artkind}
  const items=activeKeys().filter(k=>label[k]).map(k=>btn('remove',label[k],'close',k))
  return items.length?`<div class="tokens">${items.join('')}</div>`:''
}
function phoneResult() {
  return `<div class="phone-stat">${html($('result').textContent)}${activeKeys().length?btn('reset','清空筛选'):''}</div>`
}
function noResults(text='这个组合下没有匹配结果') {
  const next=state.view==='papers' ? '' : btn('to-paper','搜索论文索引','papers')
  return `<div class="blank"><h2>${html(text)}</h2><div class="row">${activeKeys().length ? btn('reset','清空筛选')+next : '<a href="#gallery">浏览图库</a>'}</div></div>`
}
function resetObservers() {
  imgObserver?.disconnect()
  moreObserver?.disconnect()
  shown=0
}
function pager(numPages,page) {
  if (numPages<2) return ''
  return `<div class="pager">${btn('pg','上一页','left',page-1,!page?'disabled':'')}
    <label><input type="number" id="pg" min="1" max="${numPages}" value="${page+1}" aria-label="跳转到页码"> / ${number(numPages)}</label>
    ${btn('pg','下一页','right',page+1,page+1>=numPages?'disabled':'')}</div>`
}
function sequence(host,total,step,render,footer='') {
  const edge=$('edge'),n=run
  let busy=false
  async function next() {
    if (busy || !isRunning(n) || shown>=total) return
    busy=true
    moreObserver?.disconnect()
    const from=shown,to=Math.min(Math.max(shown+step,restoreCount),total)
    restoreCount=0
    try {
      const markup=await render(from,to)
      if (!isRunning(n)) return
      host.insertAdjacentHTML('beforeend',markup)
      shown=to
      observeImages(host)
      edge.innerHTML=shown<total ? btn('more','继续浏览','down') : footer
      if (shown<total && 'IntersectionObserver' in window) {
        moreObserver=new IntersectionObserver(changes=>{
          if (changes.some(c=>c.isIntersecting)) next()
        },{rootMargin:'280px 0px'})
        moreObserver.observe(edge)
      }
    } catch(e) {
      if (isRunning(n)) failed(e,edge)
    } finally { busy=false }
  }
  loadNext=next
  return next()
}
let loadNext
function listArea(id='wall',cls='grid') {
  return `<div id="${id}" class="${cls}"></div><div id="edge"></div>`
}
function drawWall(list,head,byGroup=false) {
  if (!list.length) {
    content.innerHTML = head+noResults()
    return
  }
  if (byGroup) {
    const peak=Math.max(...groupsNow.map(g=>g.n))
    imageOrder=groupsNow.flatMap(g=>g.items.slice(0,cols()))
    const reuse=previewed && !head && $('clusters') && groupsNow.length>=previewed &&
      groupsNow.slice(0,previewed).every((g,i)=>g.key===conf.previews[i].key &&
        g.items.slice(0,cols()).every((r,j)=>conf.previews[i].items[j]?.[0]?.[0]===r[0]))
    if (reuse) {
      shown=previewed
      observeImages()
    } else content.innerHTML=head+listArea('clusters','clusters')
    previewed=0
    return sequence($('clusters'),groupsNow.length,reuse?3:5,(lo,hi)=>groupsNow.slice(lo,hi).map((g,i)=>section(g,i+lo,peak)).join(''))
  }
  imageOrder=list
  const cap=192,pages=Math.ceil(list.length/cap),page=Math.min(+(state.pg||1)-1,pages-1)
  const crop=list.slice(page*cap,(page+1)*cap)
  const code=pager(pages,page)
  content.innerHTML=head+(page?code:'')+listArea()
  return sequence($('wall'),crop.length,24,(lo,hi)=>crop.slice(lo,hi).map((r,i)=>card(r,!lo && i<cols())).join(''),code)
}
function drawRanks(head) {
  const list=groupsNow
  if (!list.length) {content.innerHTML=head+noResults(); return}
  const peak=Math.max(...list.map(g=>g.n))
  const table=list.map((g,i)=>`<a class="freq-line" href="${html(groupLink(g.axis,g.key))}">
    <span class="rank">${i+1}</span><strong>${html(g.label)}</strong>
    <div class="freq-bar"><b style="width:${100*g.n/peak}%"></b><span>${number(g.n)}</span></div>
    ${g.years.map(y=>`<span class="year">${number(y)}</span>`).join('')}<span>${number(g.count)}</span>${icon('right')}
  </a>`).join('')
  content.innerHTML=head+pageHead('出现频次',btn('csv','导出 CSV','download'),'每类按论文去重，点击一行看图')+
    `<div class="freq-list"><div class="freq-line legend"><span>#</span><span>${({topic:'展示内容',layout:'主图构图',mark:'图形'})[state.axis]}</span><span>论文数</span>${yrKeys.map(y=>`<span class="year">${y}</span>`).join('')}<span>图数</span><span></span></div>${table}</div>`
  imageOrder=list.flatMap(g=>g.items)
}
function exportRanks() {
  const rows=[['类别','出现论文数',...yrKeys,'图数'],...groupsNow.map(g=>[g.label,g.n,...g.years,g.count])]
  const text=rows.map(r=>r.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\ufeff',text],{type:'text/csv;charset=utf-8'}))
  a.download='TSImage-Frequency-'+state.axis+'.csv'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}

function drawPapers(ids,head,n) {
  if (!ids.length) {content.innerHTML=head+noResults(); return}
  const size=db.sizes[2],cap=120,pages=Math.ceil(ids.length/cap),page=Math.min(+(state.pg||1)-1,pages-1)
  const crop=ids.slice(page*cap,(page+1)*cap), footer=pager(pages,page)
  content.innerHTML=head+pageHead('论文索引',download(conf.downloads.table,'下载索引'))+(page?footer:'')+listArea('papers','papers')
  return sequence($('papers'),crop.length,24,async(lo,hi)=>{
    const list=crop.slice(lo,hi)
    const titles=await chunks('names',list,size,n)
    if (!isRunning(n)) return ''
    return list.map(i=>{
      const p=db.pp[i], [title,authors,hero,cover]=cell(titles,i,size)
      const pic=hero?fIndex.get(hero):cover?{0:cover[0],8:cover[1],9:cover[2]}:null
      const a=hero?`<a data-fig="${html(!!hero?hero:'')}" href="${html(hash(state,hero))}">主图</a>`:''
      return `<article class="entry">
        <a class="entry-link" href="${html(hash(state,'p/'+p[0]))}" data-paper="${html(p[0])}">
          <div class="cover">${p[6]&&pic?thumb(pic,p[1]):icon('papers')}</div>
          <div class="paper-name"><div class="small">${html(desc(p))} · ${html(p[1])} ${p[5]?'· TSFM':''}</div>
          <h3>${html(title)}</h3><div class="authors">${html(authors)}</div></div></a>
        <div class="paper-bits">${a}<span>${p[6]?p[6]+' 图':p[7]&2?'补充资料':p[7]&1?'全文':'仅题录'}</span></div>
      </article>`
    }).join('')
  },footer)
}
async function moreViews(n) {
  const is=state.view
  let data=await shard(is==='coverage'?'venues':is==='templates'?'kits':'guides')
  if (is==='coverage') data=data.filter(v=>v.n)
  if (!isRunning(n)) return
  if (is==='coverage') {
    const t=db.meta
    content.innerHTML=pageHead('会刊统计',download(conf.downloads.table,'下载索引'),`${number(t.articles)} 篇论文 · ${number(t.covered)} 篇有图 · ${number(t.figures)} 张图 · ${number(t.mains)} 张方法主图`)+
      `<div class="venue-table"><div class="venue-line legend"><span>会刊</span><span>题录</span><span>有图论文</span><span>图数</span><span>主图</span>${t.years.map(y=>`<span class="year">${y.year} 题录</span>`).join('')}</div>${data.map(v=>{
        const name=db.venues.find(a=>a[0]===v.name||a[1]===v.short)?.[0] || v.name
        return `<a class="venue-line" href="${html(hash({...empty,view:'papers',venue:name}))}"><strong>${html(v.short)}</strong><span>${number(v.n)}</span><span>${number(v.yes)}</span><span>${number(v.figs)}</span><span>${number(v.mains)}</span>${t.years.map(y=>`<span class="year">${v.years[y.year]?.[0]||0}</span>`).join('')}</a>`
      }).join('')}</div>`
  } else if (is==='templates') {
    content.innerHTML=pageHead('绘图模板',download(conf.downloads.templates,'下载全部'),'Python · 模拟数据 · SVG · PDF · PNG')+
      `<div class="kit-grid">${data.map(k=>{
        const url='templates/'+k.folder+'/'+k.name+'.png'
        return `<article class="kit"><a href="${html(url)}" target="_blank" rel="noopener"><img data-src="${html(url)}" alt="${html(k.title)}" loading="lazy"></a>
          <h3>${html(k.title)}</h3><p>${html(k.summary)}</p>
          <details><summary>替换数据</summary><p>${html(k.guide)}</p><code>${html(k.columns)}</code></details>
          <div class="row">${download('atlas/kits/'+k.name+'.zip','下载模板')}${btn('fig','论文原图','photo',k.key)}</div></article>`
      }).join('')}</div>`
  } else {
    content.innerHTML=pageHead('读图路线')+data.map(g=>{
      const items=(g.keys||[]).map(k=>fIndex.get(k)).filter(Boolean)
      return items.length ? `<section class="route"><h2>${html(g.title || g.name)}</h2><p>${html(g.why)}</p><div class="grid">${items.map(r=>`<div><h3>${html(g.steps[g.keys.indexOf(r[0])])}</h3>${card(r)}</div>`).join('')}</div></section>`:''
    }).join('')
    imageOrder=data.flatMap(g=>g.keys.map(k=>fIndex.get(k)).filter(Boolean))
  }
  observeImages()
}
function failed(e,to=content) {
  console.error(e)
  to.innerHTML=`<div class="blank"><p>部分内容未能读取</p>${btn('retry','重新加载')}</div>`
}
async function paint(keep=false) {
  if (!db) return
  const n=++run, s=state
  delete content.dataset.ready
  siblings.clear()
  content.dataset.view=s.view
  if (s.view!=='picks') seedWall=false
  if (hash(s)!=='#gallery') previewed=0
  header()
  const resultsKept=shown
  resetObservers()
  loadNext=null
  if (!keep && !previewed && !seedWall) window.scrollTo(0,0)
  if (keep) restoreCount=Math.max(restoreCount,Math.min(192,resultsKept))
  try {
    if (listViews.has(s.view) && db.remaining) {
      const pending=expandIndex()
      if (lastBase==='#gallery' && !previewed && !showing && !keep && (!conf.tiles || conf.covers)) paintFirst()
      await pending
      if (!isRunning(n)) return
    }
    let head=activeBar()
    groupsNow=[]
    if (['templates','guides','coverage'].includes(s.view)) {await moreViews(n);if(isRunning(n))content.dataset.ready=s.view;return}
    const take=facets()
    if (s.view==='papers') {
      let ids=[]
      take.forEach((ok,i)=>{if (ok) ids.push(i)})
      ids.sort((a,b)=>db.pp[b][3]-db.pp[a][3] || db.pp[b][6]-db.pp[a][6])
      ids=await search(ids,n,true)
      if (!isRunning(n)) return
      $('result').textContent=number(ids.length)+' 篇论文'
      await drawPapers(ids,head+(activeKeys().length?phoneResult():''),n)
      if(isRunning(n))content.dataset.ready=s.view
      return
    }
    const methods=s.view==='methods',freq=s.view==='frequency',art=isMedia(s.view),best=s.view==='picks'
    if (art) await getArt()
    if (!isRunning(n)) return
    const data = art ? artRows.filter(r=>material(r)===s.view) : methods ? methodsRanked : ranked
    let list = data.filter(r=>take[r[1]] && (!methods || r[5]) && (!(s.pick||best) || r[6]&1) && (!s.exclude || !r[5]) &&
      (!s.topic || field(r)===s.topic) && (!s.layout || layout(r)===s.layout) && (!s.mark || r[4].includes(s.mark)) && (!s.artkind || r.art?.kind===s.artkind))
    if (s.q) list=await search(list,n)
    if (!isRunning(n)) return
    const byGroup=!art && !freq && !best && !s.q && s.sort!=='mix' && !(methods ? s.layout : s.topic)
    if (s.unique && !freq && !byGroup) {
      const seen=new Set()
      list=list.filter(r=>!seen.has(r[1]) && seen.add(r[1]))
    }
    if (freq && s.axis==='layout') list=list.filter(r=>r[5])
    const axis = freq ? s.axis : methods ? 'layout' : 'topic'
    if (byGroup || freq) groupsNow=organize(list,axis,s.sort==='low')
    else if (s.sort==='mix' && !s.q && !art && !best) list=methods?methodGrid(list):mix(list,false)
    if (best) list.sort((a,b)=>Number(!a[5])-Number(!b[5]) || a[7]-b[7])
    rowsNow=list
    const total=list.length
    if (s.view==='gallery' && !byGroup && !s.unique) list=foldSimilar(list)
    const papers=new Set(list.map(r=>r[1])).size
    $('result').textContent=`${number(papers)} 篇 · ${number(total)} 图`
    if (total!==list.length) $('result').textContent+=` · 折叠 ${number(total-list.length)} 张`
    if (art) {
      const artCount=s.view==='slides'?number(list.length)+' 套 · '+number(list.reduce((v,r)=>v+r.art.pages,0))+' 页':number(list.length)+' 张'
      $('result').textContent=number(papers)+' 篇 · '+artCount
    }
    if (activeKeys().length || methods || art) head+=phoneResult()
    if (freq) drawRanks(head)
    else if (best && list.length) pickWall(list,head)
    else await drawWall(list,head,byGroup)
    if (isRunning(n)) {
      content.dataset.ready=s.view
      performance.mark('atlas-ready')
    }
  } catch (e) { if (isRunning(n)) failed(e) }
}

let focusOrigin, focusList=[], lastScroll=0, scale=1, shift=[0,0], drag=null, pinch=null
const touches=new Map()
function methodLinks(meta,except) {
  const rows=[meta.main,...(meta.mainExtra||[])].filter(key=>key && key!==except && fIndex.has(key)).map(key=>fIndex.get(key))
  return rows.map(r=>imageLink(r,rows.length>1||meta.mainExtra?.length?'方法主图 · '+cite(r):'方法主图')).join('')
}
const imageLink=(r,label)=>`<a href="${html(hash(state,r[0]))}" data-fig="${html(r[0])}">${html(label)}</a>`
function atPage(url,page) {
  return url && page ? url.split('#')[0]+'#page='+page : url
}
function sourceLinks(p,info=null) {
  const src=info?.supplement || p, page=info?.page
  const url=atPage(src.pdf,page?Number(page)+(src.pdfOffset||0):0)
  const local=location.protocol==='file:' ? src.local : ''
  const text=page ? 'PDF 第 '+page+' 页' : 'PDF'
  const prefix=src.version && src.version!=='正式版' ? src.version+' · ' : ''
  const localLink=local?`<a href="${html(atPage(local,page))}" target="_blank" rel="noopener">${html(prefix+text)}${icon('link')}</a>`:''
  return localLink + link(url,local?'在线 PDF':prefix+(page&&src.pdfOffset?'原图页':text)) + link(p.url,'论文')+link(p.related,p.relatedLabel||'项目')
}
function figSource(row,info,p) {
  const summary=`${p.authors}. ${p.title}. ${desc(paperAt(row))}.`
  const src=info?.supplement || p
  const url=info?.page?atPage(src.pdf,Number(info.page)+(src.pdfOffset||0)):src.pdf
  return [summary, pub(row)?[isPresentation(row)?'PPT · 第 '+slideNumber+' 页':cite(row),info.credit,info.source,isPresentation(row)?atPage(info.url,slideNumber):info.url].filter(Boolean).join('\n'):[cite(row),src.version,info.page?'PDF 第 '+info.page+' 页':'',src.version_title,url].filter(Boolean).join(' · '),p.url].filter(Boolean).join('\n')
}
function navButtons() {
  const pos=focusList.indexOf(showing)
  if (focusList.length<2 || pos<0) return ''
  return `<div class="stepper">${tool('prev','上一张','left')}<span>${number(pos+1)} / ${number(focusList.length)}</span>${tool('next','下一张','right')}</div>`
}
function modalTop(label,buttons='') {
  return `<div class="modal-head"><h2 id="view-heading">${html(label)}</h2>${buttons}${tool('close','关闭','close')}</div>`
}
function popupView(type,markup) {
  cancelLarge()
  if (!dialog.open) {
    focusOrigin=document.activeElement
    lastScroll=scrollY
  }
  const before=dialog.contains(document.activeElement)?document.activeElement.dataset.do:''
  if (msg.parentElement===dialog) document.body.append(msg)
  for (const im of dialog.querySelectorAll('img[data-src]')) imgObserver?.unobserve(im)
  currentDrawing=null
  dialog.className=type
  dialog.innerHTML=markup
  if (!dialog.open) {
    dialog.showModal()
    document.documentElement.classList.add('locked')
  }
  dialog.scrollTop=0
  const keep=['next','prev','close'].includes(before) && dialog.querySelector(`[data-do="${before}"]`)
  ;(keep || dialog.querySelector('[data-do="close"]'))?.focus({preventScroll:true})
}
let slideNumber=1, slideLoad=0
function flip(by) {
  const r=fIndex.get(showing)
  if (!isPresentation(r)) return moveFocus(by)
  showSlide(r,slideNumber+by)
}
function setFrame(im,w,h) {
  im.width=w
  im.height=h
  im.style.setProperty('--width',w+'px')
  im.style.setProperty('--aspect',String(w/h))
}
let foreground=null, lastLarge=-1000
function cancelLarge() {
  slideLoad++
  if (foreground) foreground.removeAttribute('src')
  foreground=null
}
async function loadLarge(src,n) {
  cancelLarge()
  const ticket=slideLoad, im=$('board')?.querySelector('.original')
  if (!im) return
  const now=performance.now(), rapid=now-lastLarge<880
  lastLarge=now
  const stale=()=>ticket!==slideLoad || n!==detailRun || !im.isConnected
  im.setAttribute('aria-busy','true')
  if (rapid) await pause(225)
  let hi
  for (let i=0;i<2;i++) {
    if (i) await pause(510+Math.random()*680)
    if (stale()) return
    hi=foreground=new Image()
    hi.fetchPriority='high'
    hi.src=src
    try { await hi.decode() } catch {}
    if (stale()) return
    if (hi.complete && hi.naturalWidth || (location.protocol==='file:' && !external(src))) break
  }
  foreground=null
  im.removeAttribute('aria-busy')
  if (hi.complete && hi.naturalWidth) {
    setFrame(im,hi.naturalWidth,hi.naturalHeight)
    im.src=hi.src
  } else {
    if (isPresentation(fIndex.get(showing))) {
      im.removeAttribute('src')
      im.alt='本页未能加载'
    }
    toast('图像未能加载')
  }
}
function showSlide(r,page,initial=false) {
  const field=$('slide-page')
  if (!field || !r?.art) return
  const last=r.art.pages
  slideNumber=Math.min(last,Math.max(1,Math.round(+page)||1))
  if (!initial) showDrawing()
  field.value=slideNumber
  const src=slideUrl(r,slideNumber)
  for (const el of dialog.querySelectorAll('.detail-tools>a')) el.href=src
  dialog.querySelector('[data-do="slide-prev"]').disabled=slideNumber<=1
  dialog.querySelector('[data-do="slide-next"]').disabled=slideNumber>=last
  dialog.querySelector('[data-do="slide-first"]').disabled=slideNumber<=1
  const ref=$('slide-pdf')
  if (ref) ref.href=atPage(ref.href,slideNumber)
  $('board').querySelector('.original').alt=paperAt(r)[1]+' · 幻灯片第 '+slideNumber+' 页'
  if (!initial) {
    setAddress(hash(state,r[0],slideNumber),true,!!history.state?.overlay)
    zoom(1)
  }
  loadLarge(src,detailRun)
}
function mediaBoard(r) {
  const deck = isPresentation(r)
  const requested=deck && Number(new URLSearchParams(location.hash.split('?')[1]).get('slide'))
  const cardImage=content.querySelector(`[data-fig="${CSS.escape(r[0])}"] img`)
  const cached=cardImage?.naturalWidth && cardImage.currentSrc
  const cover=cached || (conf.preview && !pub(r) && (r[6]&1) ? conf.preview+'580/'+r[0]+'.webp' : preview(r))
  const initial=requested && requested!==r.art.cover ? '' : 'src="'+html(cover)+'"'
  const control=deck?`<div class="pages" role="group" aria-label="翻阅幻灯片">
    ${btn('slide-first','首页')}${tool('slide-prev','上一页','left')}
    <label><input aria-label="幻灯片页码" id="slide-page" type="number" min="1" max="${r.art.pages}" value="${r.art.cover}" inputmode="numeric"> / ${r.art.pages}</label>
    ${tool('slide-next','下一页','right')}</div>`:''
  const name=paperAt(r)[1]+' · '+cite(r)
  return `<div class="board" id="board"><img class="original" draggable="false" ${initial} alt="${html(name)}" width="${r[8]}" height="${r[9]}" style="--width:${r[8]}px;--aspect:${r[8]/r[9]}">
  <div class="zoom">${control}${tool('minus','缩小','min')}${btn('fit','100%','','','title="还原" id="scale"')}${tool('plus','放大','plus')}
  ${tool('expand','切换大图模式','full','',false)}</div></div>`
}
function figureView(r,n) {
  const rapid=performance.now()-lastLarge<880
  const key=r[0],p=paperAt(r),topic=field(r)
  shift=[0,0]; scale=1; drag=null; pinch=null; touches.clear()
  popupView('figure-dialog'+(isPresentation(r)?' deck':''),modalTop(p[1]+' · '+cite(r),navButtons())+
    `<div class="split">${mediaBoard(r)}
    <aside class="detail"><div class="row detail-tools">${tools(key)}${tool('copy','复制出处','copy',key)}
    <a class="icon-btn" title="打开原图" aria-label="打开原图" target="_blank" rel="noopener" href="${html(full(r))}">${icon('link')}</a>
    ${download(full(r),isPresentation(r)?'当前页':pub(r)&&!isAuthor(r)?'海报':'原图')}</div><div id="detail-info" class="loading">读取详情…</div></aside></div>`)
  dialog.dataset.key=key
  if (isPresentation(r)) {
    const at=Number(new URLSearchParams(location.hash.split('?')[1]).get('slide'))
    showSlide(r,at||r.art.cover,true)
  } else loadLarge(full(r),n)
  const current=rapid?pause(220).then(()=>n===detailRun?detail(r[1]):null):detail(r[1])
  current.then(data=>{
    if (n!==detailRun) return
    const meta=data.papers[p[0]],info=pub(r)?{...r.art,...data.media?.[key]}:data.figures[key]
    const exhibit=pub(r)&&!isAuthor(r)
    const descText=info.methodBasis || info.caption || ''
    const lay=db.layouts[layout(r)]
    const methods=r[5]?btn('drill',lay.label,'','layout/'+layout(r)):''
    const chips=exhibit?tasksOf(p).filter(k=>k!=='tsfm').slice(0,3).map(k=>btn('drill',db.tasks[k],'','task/'+k)).join(''):btn('drill',db.top[topic]?.label || topic,'','topic/'+topic)+methods+
      [...r[4]].map(m=>btn('drill',db.styles[m].label,'','mark/'+m)).join('')
    const page=info.supplement || meta
    const original=isPresentation(r)&&external(info.url)?`<a id="slide-pdf" href="${html(atPage(info.url,slideNumber))}" rel="noopener noreferrer" target="_blank">整套 PDF${icon('link')}</a>`:link(info.url,exhibit?'原始海报':'原始材料')
    const other=pub(r)?original+link(info.alternate,isAuthor(r)?'另一来源':'海报 PDF')+(info.source!==meta.url?link(info.source,info.credit || '出处'):''):link(info.standalone,'单图 PDF')
    const paperLinks=sourceLinks(meta.related===info.url?{...meta,related:''}:meta,info)
    const num=page.pdfOffset && info.page ? `<p class="small">卷册第 ${number(+info.page+page.pdfOffset)} 页</p>`:''
    const title=`<button data-paper="${html(p[0])}" class="paper-title">${html(meta.title)}${icon('right')}</button>`
    const relatedMaterials=(meta.media||[]).filter(x=>x[0]!==key).map(([id,label])=>`<a data-fig="${html(id)}" href="${html(hash(state,id))}">${html(label)}</a>`).join('')
    const extra=methodLinks(meta,key)
    const refs=info.kit && conf.downloads.templates?download('atlas/kits/'+info.kit+'.zip','绘图模板'):''
    $('detail-info').className=''
    $('detail-info').innerHTML=`<div class="source">${html(desc(p))}${p[5]?' · TSFM':''}${r[5]?' · 方法主图':''}</div>${title}
      <div class="row links">${btn('paper',p[6]?'同篇 '+p[6]+' 图':'论文详情','papers',p[0])}${extra}${relatedMaterials}${other}${paperLinks}${refs}</div>${num}
      <div id="drawing"></div>
      <div class="tags">${chips}</div>
      ${descText?`<p class="insight">${html(descText)}</p>`:''}
      ${info.note?`<p class="small">${html(info.note)}</p>`:''}
      ${info.cap?`<p class="caption" lang="en">${html(info.cap)}</p>`:''}
      <div class="small meta-foot">${html(key)} · ${isPresentation(r)?'共 '+info.pages+' 页':r[8]+' × '+r[9]}</div>`
    currentDrawing={r,info,meta}
    showDrawing()
  }).catch(e=>{if(n===detailRun)failed(e,$('detail-info'))})
}
async function paperView(i,n) {
  const p=db.pp[i]
  popupView('paper-dialog',modalTop(p[1])+'<div class="loading">读取论文…</div>')
  const [meta]=await Promise.all([record(i),p[7]&2?getArt():null,expandIndex()])
  if (n!==detailRun) return
  const list=allFigures(i), extra=pubByPid.get(p[0]) || []
  focusList=[...list,...extra].map(r=>r[0])
  const year=meta.event && meta.event!==p[3] ? ' · '+venue(p)+' '+meta.event+' 年会':''
  const track=!meta.track || /^(conference|journal|main|main conference)$/i.test(meta.track) ? '' : ' · '+meta.track
  const tags=tasksOf(p).map(k=>btn('drill',db.tasks[k],'','task/'+k)).join('')
  const trackText=track.includes(String(meta.event)) ? track : track+year
  const row=(rows)=>`<div class="paper-grid">${rows.map((r,j)=>`<a href="${html(hash(state,r[0]))}" data-fig="${html(r[0])}" class="mini-card">${thumb(r,cite(r),j<4)}<span>${html(cite(r))}${pub(r)&&!isAuthor(r)?'':' · '+(r[5]?'方法主图':html(db.top[field(r)]?.label || field(r)))}</span></a>`).join('')}</div>`
  popupView('paper-dialog',modalTop(p[1])+`<div class="paper-body">
    <div class="source">${html(desc(p)+trackText)}</div><h1>${html(meta.title)}</h1>
    <p class="authors">${html(meta.authors)}</p><div class="row links">${methodLinks(meta)}${sourceLinks(meta)}</div>
    <div class="tags">${tags}</div>
    ${list.length?row(list):''}
    ${supplements.map((k,j)=>{const rows=extra.filter(r=>material(r)===k);return rows.length?'<h2>'+['Poster','PPT','作者配图'][j]+'</h2>'+row(rows):''}).join('')}
    ${!list.length&&!extra.length?'<p class="small">当前收录了论文题录。</p>':''}
    <div class="small meta-foot">${html([p[0],meta.doi].filter(Boolean).join(' · '))}</div></div>`)
  observeImages(dialog)
}
function zoom(x,dx=0,dy=0) {
  const container=$('board')
  if (!container) return
  const before=scale
  scale=Math.max(1,Math.min(8,Math.round(x*100)/100))
  const im=container.querySelector('.original')
  const d=[dx,dy], size=[container.clientWidth,container.clientHeight]
  const box=[im.clientWidth,im.clientHeight]
  shift=shift.map((v,i)=>{
    const end=Math.max(0,(box[i]*scale-size[i]+48)/2)
    return Math.min(end,Math.max(-end,(v-d[i])*scale/before+d[i]))
  })
  im.style.transform=`translate(${shift[0]}px,${shift[1]}px) scale(${scale})`
  $('scale').textContent=Math.round(scale*100)+'%'
  container.classList.toggle('zoomed',scale>1)
}
function moveFocus(by) {
  const i=focusList.indexOf(showing)
  if (i===-1 || focusList.length<2) return
  openFocus(focusList[(i+by+focusList.length)%focusList.length],true)
}
const visualSteps={
 T:'同一时刻在各行纵向对齐，分清观测、预测和缺失区间。对齐边界、线宽和局部放大窗。',
 L:'标出坐标范围、刻度间距和量纲。对照线的实虚、点型和端点标签按视觉权重分配。',
 H:'保持行列顺序、单元格比例和组间缝隙，在可比面板上共用色域和色标。',
 S:'匹配点径、透明度与叠放顺序。为代表样本留出标注空隙，保留投影的真实相对位置。',
 B:'复用分组间距、柱宽和直接标注方式。核对零基线、单位和误差线定义。',
 I:'明确密度归一化和分箱规则。控制轮廓线、透明度、山脊间距以及边缘分布的位置。',
 U:'把中心估计和区间分层，说明区间计算方式及覆盖率，避免色带叠加造成误读。',
 Q:'对齐分组、四分位线和中位数。准确标明箱须、离群点和密度范围。',
 G:'将气泡面积对应到真实量值，前沿只由满足优劣方向的非支配点组成。',
 R:'保持各轴角度和排列顺序统一，标清半径量纲与方向，弱化极坐标网格。',
 D:'依据真实比例划分面积，对齐起始角、类别顺序和外侧引线。',
 F:'沿输入到输出检查每条路径，主路径、旁路、共享参数和重复层分别用稳定的视觉编码。',
 C:'标出关键事件、阶段边界和前后依赖。用少量符号建立跨面板对应关系。',
 A:'复用参考的投影视角、透视缩短和遮挡次序。曲面与轨迹从真实坐标生成，控制网格密度。',
 M:'固定地图投影、空间边界与可比色标，只强调能支持论文结论的区域。',
 X:'区分提示、输入、输出与评注，按信息层级控制字号、缩进、行距和高亮范围。',
 N:'先安放关键节点，明确边方向和权重，减小交叉并给节点标签留白。',
 V:'按实际时间步排列帧并标注跨度。同一对象位置、裁切和视角在可比面板中保持一致。',
 K:'流带宽度按真实流量计算，保持分支、合并处的数量关系和颜色来源。',
 J:'区分起终点、方向和停留区，在必要处使用局部放大，标清空间尺度。',
 W:'按真实名次排列方法，标清指标优劣方向与统计检验，组间连线以检验结果为准。'
}
function drawingText(r,info,meta) {
  const key=r[0], p=paperAt(r), deck=isPresentation(r)
  const frame=deck?'PPT 第 '+slideNumber+' 页':cite(r)
  const relative=deck?slideUrl(r,slideNumber):full(r)
  const publicPage=location.protocol==='https:' && !['localhost','127.0.0.1','[::1]'].includes(location.hostname)
  const url=publicPage ? new URL(relative,location.href).href : relative
  const ink=deck?info.inks?.[slideNumber-1]:info.pal
  const colors=(ink?.match(/[A-F0-9]{6}/g)||[]).map(c=>'#'+c)
  const poster=pub(r)&&!isAuthor(r)
  const kind=r[5]?'方法主图':poster?deck?'报告页':'学术海报':db.top[field(r)]?.label || info.kind || '论文插图'
  const layoutName=r[5]?db.layouts[layout(r)]?.label:''
  const shape=conf.forms[key] || info.form || [...r[4]].map(c=>db.styles[c]?.label).filter(Boolean).slice(0,3).join('、')
  const ratio=(r[8]/r[9]).toFixed(2).replace(/\.?0+$/,'')
  const composition=info.compose || (r[5]?db.layouts[layout(r)]?.hint:'') || (poster?'提取这页最值得借鉴的分区、图文占比和对齐关系，把核心区域转成适合论文栏宽的独立插图。':'量出各分面的相对宽高、共享轴、边距、间距和标注位置，按相同的阅读顺序组织我的内容。')
  const specifics=info.compose||poster?'':[...r[4]].filter(c=>!r[5]||c!=='F').map(c=>visualSteps[c]).filter(Boolean).slice(0,2).join('')
  const form=[kind,layoutName,shape].filter(Boolean).join(' · ')
  const text=[
    '请参考《'+meta.title+'》的 '+frame+'（'+desc(p)+'），用我论文里的内容重绘一张可以直接投稿的图。',
    '参考原图 '+url,
    '先打开原图，复刻它的版式、配色逻辑和标注风格。如果打不开，请让我上传参考图。',
    '',
    '请先读我提供的论文、草图、代码和数据，确定这张图要表达的核心关系。缺少关键材料时只问必要的问题。沿用我的术语、符号与真实数值，不搬用参考论文的模块、数据或结论。',
    '',
    '参考形式　'+form+'，宽高比约 '+ratio+' ∶ 1。按我的版面调整，优先保证缩小到论文栏宽时可读。',
    '构图　'+composition+specifics,
    '配色　'+(colors.length?'从图中取样的近似色为 '+colors.join('、')+'。':'请先提取原图的主色和强调色。')+'对照原图辨别底色、填色、线色与强调色的用途，匹配透明度和渐变方向。同一对象跨面板保持同色，并用线型、符号或纹理辅助辨认。',
    '细节　匹配标题、正文、公式和注释的字号层级。统一边距、描边粗细、圆角、箭头及引线端点。标签就近放置，避开数据与连线。',
    r[5]?'逐个核对输入输出、张量形状和信息流。参考图中没有对应内容的部件可以舍去，突出我论文的关键改动。':'若涉及实验结果，核对坐标轴、单位、图例、统计口径和误差范围。没有数据的地方不要虚构曲线或数值。',
    '',
    '请直接完成绘图，保留可编辑源文件和可复现代码。图层按语义分组，文字保持可编辑，导出一致的 SVG、矢量 PDF 和高清 PNG。用论文实际栏宽检查遮挡、裁切和清晰度，修正后再交付。'
  ].join('\n')
  return {text,colors}
}
let currentDrawing=null
function showDrawing() {
  const holder=$('drawing')
  if (!holder || !currentDrawing || currentDrawing.r[0]!==showing) return
  const {r,info,meta}=currentDrawing
  const {text,colors}=drawingText(r,info,meta)
  const ink=colors.map(c=>`<i title="${c}" style="background:${c}"></i>`).join('')
  const open=holder.querySelector('details')?.open
  holder.innerHTML=`<div class="prompt-actions">${btn('prompt-copy','复制绘图 Prompt','copy','','class="prompt-copy"')}<div class="swatch" aria-label="${html(colors.join(' '))}">${ink}</div></div>
    <details ${open?'open':''}><summary title="预览绘图 Prompt">预览</summary><div class="prompt-content" tabindex="0">${html(text)}</div></details>`
}
async function writeText(text) {
  try {await navigator.clipboard.writeText(text)}
  catch {
    const temp=document.createElement('textarea')
    temp.value=text
    temp.readOnly=true
    temp.setAttribute('aria-label','复制内容')
    temp.style.cssText='position:fixed;top:0;opacity:0;font-size:16px'
    const before=document.activeElement
    dialog.append(temp)
    try {
      temp.select()
      temp.setSelectionRange(0,text.length)
      if (!document.execCommand('copy')) throw Error()
    } finally {temp.remove();before?.focus({preventScroll:true})}
  }
}
async function copyDrawing() {
  const pane=$('drawing')?.querySelector('.prompt-content')
  if (!pane) return
  try {
    await writeText(pane.textContent)
    const button=pane.closest('#drawing')?.querySelector('.prompt-copy')
    if (button && pane.isConnected) {
      button.style.minWidth=button.offsetWidth+'px'
      button.innerHTML=icon('check')+'已复制'
      button.setAttribute('aria-live','polite')
      clearTimeout(button.resetTimer)
      button.resetTimer=setTimeout(()=>{button.innerHTML=icon('copy')+'复制绘图 Prompt';button.style.minWidth=''},1600)
    }
  } catch {
    if (!pane.isConnected) return
    pane.closest('details').open=true
    const range=document.createRange()
    range.selectNodeContents(pane)
    const selected=getSelection()
    selected.removeAllRanges()
    selected.addRange(range)
    pane.focus()
    toast('已选中提示词，请手动复制')
  }
}
async function copySource(key) {
  try {
    const r=fIndex.get(key), d=await detail(r[1])
    const text=figSource(r,pub(r)?{...r.art,...d.media?.[key]}:d.figures[key],d.papers[paperAt(r)[0]])
    await writeText(text)
    toast('已复制出处')
  } catch { toast('未能复制，请从图旁打开原文') }
}
function refreshIcons(key) {
  for (const b of document.querySelectorAll('[data-do="compare"]')) {
    if (b.dataset.value!==key) continue
    const on=basket.has(key)
    marked(b,on)
    b.title=on?'移出对比':'加入对比'
    b.setAttribute('aria-label',b.title)
  }
}
function showTray() {
  const tray=$('tray')
  tray.hidden=basket.size===0
  tray.innerHTML=`<div class="tray-pics">${[...basket].map(key=>{
    const r=fIndex.get(key)
    return `<button class="selected-pic" title="移出 ${html(paperAt(r)[1])}" aria-label="移出 ${html(paperAt(r)[1])}" data-do="compare" data-value="${html(key)}">${thumb(r,paperAt(r)[1],true)}${icon('close')}</button>`
  }).join('')}</div>${btn('show-pair',basket.size===1?'再选一张':'对比 '+basket.size+' 张','pair','','class="primary" '+(basket.size<2?'disabled':''))}${tool('clear-pair','清空对比','close')}`
}
function compareView() {
  const list=[...basket].map(k=>fIndex.get(k)).filter(Boolean)
  focusList=list.map(r=>r[0])
  popupView('pair-dialog',modalTop('对比 '+list.length+' 张图')+`<div class="compare" style="--n:${list.length}">${list.map(r=>`<div><a class="compare-pic" data-fig="${html(r[0])}" href="${html(hash(state,r[0]))}"><img src="${html(full(r))}" alt="${html(paperAt(r)[1])}"></a><h3>${html(paperAt(r)[1])}</h3><p>${html(desc(paperAt(r))+' · '+cite(r))}</p>${imageLink(r,'查看详情')}</div>`).join('')}</div>`)
}

function tidy(st) {
  if (!db) return st
  if (st.task==='tsfm') {st.task='';st.ts='1'}
  if (!own(db.tasks,st.task)) st.task=''
  if (!own(db.styles,st.mark)) st.mark=''
  if (!own(db.top,st.topic)) st.topic=''
  if (!own(db.layouts,st.layout)) st.layout=''
  if (!db.venues.some(a=>a[0]===st.venue)) st.venue=''
  if (!db.domains.includes(st.scope)) st.scope=''
  if (st.view!=='frequency') st.axis='topic'
  if (st.view==='methods' || st.layout || st.view==='frequency' && st.axis==='layout') st.exclude=''
  if (st.view==='frequency' || st.view==='picks') st.unique=''
  if (st.view!=='public') st.artkind=''
  if (st.view!=='papers') st.status=''
  if (st.view==='picks') st.pick=''
  if (['papers','slides','posters'].includes(st.view)) for (const name of ['pick','topic','layout','mark','unique','exclude']) st[name]=''
  if (st.view==='public') st.pick=''
  return st
}
function navigate(chunk,replace=false) {
  const next=tidy({...state,pg:'',...chunk})
  const url=hash(next)
  if (url!==location.hash && !setAddress(url,replace)) return
  forward=true
  sync()
}
function closeView() {
  if (holdGrid) {holdGrid=false;observeImages()}
  if (!dialog.open && !showing) return
  cancelLarge()
  detailRun++
  showing=''
  currentDrawing=null
  if (dialog.open) dialog.close()
  if (msg.parentElement===dialog) document.body.append(msg)
  for (const im of dialog.querySelectorAll('img[data-src]')) imgObserver?.unobserve(im)
  dialog.removeAttribute('data-key')
  dialog.replaceChildren()
  document.documentElement.classList.remove('locked')
  focusOrigin?.focus?.({preventScroll:true})
  window.scrollTo(0,lastScroll)
}
function closeRequest() {
  if (history.state?.overlay) history.back()
  else {
    setAddress(hash(state),true)
    closeView()
  }
}
async function focus(to) {
  const n=++detailRun
  showing=to
  if (to==='compare' && basket.size>1) return compareView()
  if (to.startsWith('pub-')) await getArt()
  else if (!to.startsWith('p/') && !fIndex.has(to)) await expandIndex()
  if (n!==detailRun) return
  if (to.startsWith('p/') && pIndex.has(to.slice(2))) return paperView(pIndex.get(to.slice(2)),n)
  if (fIndex.has(to)) {
    if (!focusList.includes(to)) {
      const r=fIndex.get(to)
      const group=groupsNow.find(g=>g.key===(state.view==='methods'?layout(r):field(r)))
      focusList=(group?.rows || imageOrder).map(t=>t[0])
    }
    return figureView(fIndex.get(to),n)
  }
  popupView('paper-dialog',modalTop('当前图库没有这条记录')+'<div class="blank"><a href="#gallery">返回图库</a></div>')
}
function openFocus(to,keep=false,rows=imageOrder) {
  if (!to || !db) return
  panels()
  if (!keep && !dialog.open) focusList=rows.map(r=>r[0])
  const replace=dialog.open
  if (!setAddress(hash(state,to),replace,!replace || !!history.state?.overlay)) return
  focus(to).catch(e=>failed(e,dialog))
}
const spots=new Map()
let forward=false, restoreCount=0
function takeSpot() {
  const line=$('top').getBoundingClientRect().bottom+3
  const holder=$('edge')?.previousElementSibling
  if (!holder) return {px:scrollY}
  const items=Array.from(holder.children)
  const i=items.findIndex(x=>x.getBoundingClientRect().bottom>line)
  return i<1?{px:scrollY}:{i,offset:items[i].getBoundingClientRect().top-line}
}
function restoreSpot(spot) {
  if (!spot) return
  if (spot.px!=null) return window.scrollTo(0,spot.px)
  const item=$('edge')?.previousElementSibling?.children[spot.i]
  if (item) {
    const line=$('top').getBoundingClientRect().bottom+3
    window.scrollBy(0,item.getBoundingClientRect().top-line-spot.offset)
  }
}
async function sync() {
  if (!db) return
  const back=!forward
  forward=false
  panels()
  keyPending=false
  clearTimeout(inputsTimer)
  const [next,overlay]=readHash()
  const base=hash(tidy(next))
  if (base!==lastBase) {
    if (lastBase) {
      spots.set(lastBase,takeSpot())
      if (spots.size>35) spots.delete(spots.keys().next().value)
    }
    const spot=back ? spots.get(base) : null
    restoreCount=spot?.i ? spot.i+14 : 0
    if (dialog.open) closeView()
    state=next
    lastBase=base
    focusList=[]
    imageOrder=[]
    await paint()
    if (base!==lastBase || overlay!==readHash()[1]) return
    restoreSpot(spot)
    if (spot) requestAnimationFrame(()=>{if (base===lastBase) restoreSpot(spot)})
  } else state=next
  if (overlay) await focus(overlay)
  else closeView()
}
function reset() {
  navigate({...empty,view:state.view,sort:state.sort,axis:state.axis})
}
function setSort(mode) {
  navigate({sort:mode})
}
function applyFilters() {
  const patch={}
  for (const e of $('filters').querySelectorAll('[name]')) patch[e.name]=e.type==='checkbox' ? (e.checked?'1':'') : e.value
  navigate(patch)
}
function change(op,value='') {
  switch (op) {
    case 'top': return scrollTo(0,0)
    case 'menu': return panels($('more').hidden?'more':'')
    case 'filter': return panels($('filters').hidden?'filters':'')
    case 'clear-panel':
      for (const e of $('filters').querySelectorAll('[name]')) {e.value=''; e.checked=false}
      return
    case 'apply': return applyFilters()
    case 'remove': return navigate({[value]:''})
    case 'reset': return reset()
    case 'csv': return exportRanks()
    case 'ts': return navigate({ts:state.ts || state.scope ? '' : '1',scope:''})
    case 'pg': return navigate({pg:+value?String(+value+1):''})
    case 'to-paper': return navigate({view:'papers'})
    case 'more': return loadNext?.()
    case 'similar': return toggleSimilar(value)
    case 'pick-jump': {
      const node=$(value)
      if (node) {
        node.focus({preventScroll:true})
        node.scrollIntoView({block:'start'})
      }
      return
    }
    case 'compare': {
      if (basket.has(value)) basket.delete(value)
      else if (basket.size>=3) return toast('一次最多对比三张图')
      else basket.add(value)
      refreshIcons(value)
      showTray()
      if (dialog.open) toast(basket.has(value)?'已加入对比':'已移出对比')
      return
    }
    case 'clear-pair':
      for (const id of [...basket]) {basket.delete(id); refreshIcons(id)}
      return showTray()
    case 'show-pair':return openFocus('compare')
    case 'copy': return copySource(value)
    case 'prompt-copy': return copyDrawing()
    case 'close': return closeRequest()
    case 'prev': return moveFocus(-1)
    case 'slide-first':return showSlide(fIndex.get(showing),1)
    case 'slide-prev':return flip(-1)
    case 'slide-next':return flip(1)
    case 'next': return moveFocus(1)
    case 'fit': return zoom(1)
    case 'minus': return zoom(scale/1.45)
    case 'plus': return zoom(scale*1.45)
    case 'expand':
      marked(dialog.querySelector('[data-do="expand"]'),dialog.classList.toggle('expanded'))
      return zoom(1)
    case 'fig': return openFocus(value)
    case 'paper': return openFocus('p/'+value)
    case 'drill': {
      const [axis,key]=value.split('/')
      return navigate({...empty,view:axis==='layout'?'methods':'gallery',[axis]:key})
    }
    case 'retry':return location.reload()
  }
}
function searchNow() {
  clearTimeout(inputsTimer)
  keyPending=false
  const next=['coverage','templates','guides'].includes(state.view)?'gallery':state.view
  navigate({view:next,q:find.value.trim()},!!state.q)
}
function bind() {
  if ('scrollRestoration' in history) history.scrollRestoration='manual'
  addEventListener('hashchange',sync)
  addEventListener('scroll',()=>{$('backtop').hidden=scrollY<innerHeight},{passive:true})
  for (const screen of [mobile,tablet]) screen.addEventListener('change',()=>{
    if (!dialog.open && $('clusters')) paint(true)
  })
  document.addEventListener('click',e=>{
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
    if (!e.target.closest('.popup,#filter-toggle,#menu-toggle')) panels()
    const b=e.target.closest('button,a,[data-paper]')
    if (!b) return
    if (b.classList.contains('jump')) {e.preventDefault();content.focus();return}
    const {fig,paper,sort,do:op,value}=b.dataset
    if (fig || paper) {
      e.preventDefault()
      const group=b.closest('.bucket')?.dataset.group
      return openFocus(fig||'p/'+paper,false,groupsNow.find(g=>g.key===group)?.rows)
    }
    if (sort) return setSort(sort)
    if (op) {e.preventDefault(); return change(op,value)}
    if (b.matches('a[href^="#"]') && b.hash!==location.hash) forward=true
    if (b.closest('#more')) panels()
    if (b.closest('#views')) {
      const view=b.hash.slice(1)
      const k=state.view
      const within=['gallery','methods','frequency','picks',...supplements]
      if (within.includes(view) && within.includes(k) && view!==k) {
        e.preventDefault()
        const order=view==='methods' ? 'mix' : k==='methods' && state.sort==='mix' ? 'high' : ['gallery','frequency','methods'].includes(k)&&!(view==='frequency'&&state.sort==='mix')?state.sort:'high'
        return navigate({view,sort:order,axis:view==='frequency'&&k==='methods'?'layout':'topic',layout:'',topic:'',mark:'',exclude:'',unique:'',pick:'',artkind:''})
      }
    }
    if (b.getAttribute('href')===location.hash && !b.download) window.scrollTo(0,0)
  })
  document.addEventListener('change',e=>{
    const f=e.target
    if (f.id==='slide-page') showSlide(fIndex.get(showing),f.value)
    if (f.id==='stat-axis') navigate({axis:f.value})
    if (f.id==='pg' && f.checkValidity()) navigate({pg:+f.value===1?'':f.value})
  })
  document.addEventListener('keydown',e=>{
    const typing=e.target.matches('input,textarea,select') || e.target.isContentEditable
    if (e.key==='Escape') {
      if (dialog.open) return
      if (!$('more').hidden || !$('filters').hidden) {e.preventDefault();$($('more').hidden?'filter-toggle':'menu-toggle').focus();panels();return}
      if (e.target===find && find.value) {e.preventDefault();find.value='';searchNow()}
    }
    if (e.isComposing) return
    if (e.key==='Enter' && e.target===find) searchNow()
    if (e.key==='Enter' && ['pg','slide-page'].includes(e.target.id)) e.target.blur()
    if (e.metaKey || e.ctrlKey || e.altKey || typing) return
    if (!dialog.open && e.key==='/') {e.preventDefault();find.focus();find.select()}
    if (dialog.classList.contains('figure-dialog') && dialog.open) {
      if (e.key==='ArrowLeft') {e.preventDefault();e.shiftKey?moveFocus(-1):flip(-1)}
      if (e.key==='ArrowRight') {e.preventDefault();e.shiftKey?moveFocus(1):flip(1)}
      if ($('slide-page') && ['PageUp','PageDown','Home','End'].includes(e.key)) {
        e.preventDefault()
        if (e.key.startsWith('Page')) flip(e.key==='PageUp'?-1:1)
        else showSlide(fIndex.get(showing),e.key==='Home'?1:Infinity)
      }
      if (e.key==='+' || e.key==='=') zoom(scale*1.45)
      if (e.key==='-') zoom(scale/1.45)
      if (e.key==='0') zoom(1)
    }
  })
  const onSearch=e=>{
    clearTimeout(inputsTimer)
    if (e.isComposing) return
    if (!find.value.trim()) return searchNow()
    keyPending=true
    inputsTimer=setTimeout(searchNow,300)
  }
  find.addEventListener('input',onSearch)
  find.addEventListener('compositionend',onSearch)
  dialog.addEventListener('close',()=>{
    if (!dialog.open && showing) {
      setAddress(hash(state),true)
      closeView()
    }
  })
  dialog.addEventListener('cancel',e=>{e.preventDefault();closeRequest()})
  dialog.addEventListener('click',e=>{
    if (e.target!==dialog) return
    const b=dialog.getBoundingClientRect()
    if (e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom) closeRequest()
  })
  dialog.addEventListener('wheel',e=>{
    if (!e.target.closest('#board') || e.ctrlKey) return
    e.preventDefault()
    const r=$('board').getBoundingClientRect()
    zoom(scale*(e.deltaY>0?.85:1.18),e.clientX-r.x-r.width/2,e.clientY-r.y-r.height/2)
  },{passive:false})
  const gap=()=>{
    const [a,b]=touches.values()
    return Math.hypot(a.x-b.x,a.y-b.y)||1
  }
  const fromCenter=(x,y)=>{
    const r=$('board').getBoundingClientRect()
    return [x-r.x-r.width/2,y-r.y-r.height/2]
  }
  dialog.addEventListener('pointerdown',e=>{
    const board=e.target.closest('#board')
    if (!board || e.button!==0 || e.target.closest('.zoom')) return
    touches.set(e.pointerId,{x:e.clientX,y:e.clientY})
    board.setPointerCapture(e.pointerId)
    if (touches.size>=2) {
      drag=null
      pinch={gap:gap(),scale}
    } else drag={id:e.pointerId,x:e.clientX,y:e.clientY,cx:shift[0],cy:shift[1]}
  })
  dialog.addEventListener('pointermove',e=>{
    if (!touches.has(e.pointerId)) return
    touches.set(e.pointerId,{x:e.clientX,y:e.clientY})
    if (pinch && touches.size===2 && $('board')) {
      const [a,b]=touches.values()
      return zoom(pinch.scale*gap()/pinch.gap,...fromCenter((a.x+b.x)/2,(a.y+b.y)/2))
    }
    if (!drag || drag.id!==e.pointerId || scale===1) return
    shift=[drag.cx+e.clientX-drag.x,drag.cy+e.clientY-drag.y]
    zoom(scale)
  })
  const release=e=>{
    if (!touches.delete(e.pointerId)) return
    const d=drag,pinched=pinch
    drag=null
    if (!touches.size) pinch=null
    if (pinched || !d || d.id!==e.pointerId || e.type==='pointercancel' || !$('board')) return
    const dx=e.clientX-d.x,dy=e.clientY-d.y
    if (Math.abs(dx)>48 && Math.abs(dx)>Math.abs(dy) && scale===1) return flip(dx>0?-1:1)
    if (Math.abs(dx)+Math.abs(dy)<7) zoom(scale>1?1:2.25,...fromCenter(e.clientX,e.clientY))
  }
  dialog.addEventListener('pointerup',release)
  dialog.addEventListener('pointercancel',release)
}
async function start() {
  ;[state,showing]=readHash()
  lastBase=hash(state)
  holdGrid=!!showing
  if (listViews.has(state.view) && conf.totals[1]>conf.totals[2]+conf.picked[0]-conf.picked[1]) shard('gallery').catch(()=>{})
  if (isMedia(state.view) || showing.startsWith('pub-')) shard('public').catch(()=>{})
  if (state.q && state.view!=='picks' && !['templates','guides','coverage'].includes(state.view)) indexed(termsOf(state.q),true)
  paintFirst()
  const earlyQuery=find.value
  db=await coreJob
  yrKeys=db.meta.years.map(y=>y.year)
  taskKeys=Object.keys(db.tasks)
  let start=0
  db.pp.forEach((p,i)=>{pIndex.set(p[0],i); offsets[i]=start;start+=p[6]})
  db.ff.forEach((r,i)=>{
    r.fi=r.pop()
    r.methodIndex=i
    fIndex.set(r[0],r)
    if (r[5]) mainKeys[r[1]]=true
  })
  ranked=db.ff.slice().sort((a,b)=>a[7]-b[7])
  const methodScore=r=>r[6]&1?r[7]:(db.methodOrder?.[r[0]]??r[7]+200)
  methodsRanked=ranked.filter(r=>r[5]).sort((a,b)=>methodScore(a)-methodScore(b))
  if (find.value!==earlyQuery || find.value.trim() && !state.q) setAddress(hash({...state,q:find.value.trim()}),true)
  lastBase=''
  showing=''
  menu()
  bind()
  await sync()
}
start().catch(e=>{
  if ($('wall')?.dataset.seed==='picks') {
    const retry=document.createElement('div')
    retry.className='blank'
    retry.innerHTML=btn('retry','重新加载图库')
    retry.querySelector('button').onclick=()=>location.reload()
    content.prepend(retry)
    return
  }
  failed(e)
  content.querySelector('button')?.addEventListener('click',()=>location.reload())
})
})()
