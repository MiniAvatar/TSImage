(() => {
  if (location.hash && location.hash !== '#picks') return
  const $ = id => document.getElementById(id)
  const c = JSON.parse($('config').textContent)
  if (!c.lead?.length) return
  const esc = v => String(v ?? '').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]))
  const icon = d => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`
  const [count,methods] = c.picked
  const caption = (count-methods) ? `<button data-do="pick-jump" data-value="pick-analysis">${icon('M6 9l6 6 6-6')}实验与分析 ${count-methods}</button>` : ''
  const cards = c.lead.map(([r,p,venue,label],i)=>{
    const key=esc(r[0]),title=esc(p[1]),num=esc(r[2]),kind=esc(label)
    const id=encodeURIComponent(r[0]),paper=encodeURIComponent(p[0])
    const cite=/^T\d+$/.test(num)?'Table '+num.slice(1):/^\d+|^[a-z]\.?\d+/i.test(num)?'Fig. '+num:num
    const alt=title+' · '+kind+' · '+cite
    const thumb=c.preview?c.preview+'368/'+id+'.webp':c.pictures+'thumbs/'+id+'.webp'
    return `<article class="card" data-key="${key}"><a class="picture" href="#picks?fig=${id}" data-fig="${key}" aria-label="${alt}"><img data-src="${esc(thumb)}" width="${Number(r[8])}" height="${Number(r[9])}" decoding="async" alt="${alt}"${i===0?' fetchpriority="high"':''}></a>
      <div class="byline"><div class="meta"><div class="name"><a href="#picks?paper=${paper}" data-paper="${esc(p[0])}" title="${title}">${title}</a></div>
      <div class="small">${esc(venue)} ${esc(p[3])}<i>·</i>${cite}<span><i>·</i>${kind}</span></div></div>
      <div class="card-tools"><button data-do="compare" data-value="${key}" class="icon-btn" title="加入对比" aria-label="加入对比" aria-pressed="false">${icon('M12 2v20M9 5H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h5M15 5h5a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-5')}</button></div></div></article>`
  }).join('')
  const content=$('content')
  content.dataset.view=$('bar').dataset.view='picks'
  $('sort').hidden=true
  $('views').querySelector('[href="#picks"]').setAttribute('aria-current','page')
  $('result').textContent=count+' 篇 · '+count+' 图'
  content.innerHTML=`<div id="wall" class="grid" data-seed="picks"><div id="pick-methods" class="pick-label" tabindex="-1"><h2>方法主图</h2><span>${methods} 张</span>${caption}</div>${cards}</div>`
  const bytes=JSON.parse($('preview-bytes')?.textContent || '{}')
  const images=[...content.querySelectorAll('img[data-src]')]
  const visible=images.filter(i=>i.getBoundingClientRect().top<innerHeight+12)
  for (const im of visible) {
    const id=im.closest('[data-key]').dataset.key
    if (bytes[id]) im.dataset.backup=im.dataset.src
    im.src=bytes[id]?'data:image/webp;base64,'+bytes[id]:im.dataset.src
    im.removeAttribute('data-src')
  }
  performance.mark('atlas-first')
})()
