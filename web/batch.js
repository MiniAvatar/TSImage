(() => {
  const wall=document.querySelector('#wall[data-seed="picks"]')
  if (!wall) return
  const block=document.currentScript.previousElementSibling
  const data=JSON.parse(block.textContent)
  const imgs=[...wall.querySelectorAll('img[data-src]')].filter(i=>i.getBoundingClientRect().top<innerHeight+12)
  for (const im of imgs) {
    const src=data[im.closest('[data-key]').dataset.key]
    if (!src) continue
    const fallback=im.dataset.src
    im.removeAttribute('data-src')
    im.addEventListener('error',()=>{im.src=fallback},{once:true})
    im.src=src
  }
  block.remove()
})()
