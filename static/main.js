async function fetchCartCount(){
  const res = await fetch('/api/cart_count')
  if(res.ok){
    const data = await res.json()
    const el = document.getElementById('cart-count')
    if(el) el.textContent = data.count
  }
}
document.addEventListener('DOMContentLoaded', function(){
  fetchCartCount()
  const search = document.getElementById('search')
  if(search){
    let t
    search.addEventListener('input', function(){
      clearTimeout(t)
      t = setTimeout(async ()=> {
        const q = encodeURIComponent(search.value)
        const res = await fetch('/api/products?q='+q)
        const items = await res.json()
        const grid = document.getElementById('product-grid')
        grid.innerHTML = ''
        items.forEach(p=>{
          const col = document.createElement('div')
          col.className = 'col-md-4 mb-4'
          col.innerHTML = `<div class="card h-100 shadow-sm product-card"><img src="${p.image_url}" class="card-img-top" style="height:220px;object-fit:cover"><div class="card-body d-flex flex-column"><h5 class="card-title">${p.title}</h5><p class="card-text text-truncate">${p.description}</p><div class="mt-auto"><div class="d-flex justify-content-between align-items-center mb-2"><strong>$${p.price.toFixed(2)}</strong><small class="text-muted">Stock: ${p.stock}</small></div><a href="/product/${p.id}" class="btn btn-outline-primary w-100">View</a></div></div></div>`
          grid.appendChild(col)
        })
      },300)
    })
  }
  const addBtn = document.getElementById('addToCart')
  if(addBtn){
    addBtn.addEventListener('click', async function(){
      const qty = parseInt(document.getElementById('qty').value || '1')
      const res = await fetch('/api/cart', {method:'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({product_id: window.PRODUCT_ID, quantity: qty})})
      const data = await res.json()
      const msg = document.getElementById('product-msg')
      if(res.ok){
        msg.innerHTML = `<div class="alert alert-success">${data.message}</div>`
        fetchCartCount()
      } else {
        msg.innerHTML = `<div class="alert alert-danger">${data.error || 'Error'}</div>`
      }
    })
  }
})
