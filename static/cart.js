async function loadCart(){
  const res = await fetch('/api/cart')
  if(!res.ok) return
  const data = await res.json()
  const tbody = document.getElementById('cart-body')
  tbody.innerHTML = ''
  let total = 0
  data.forEach(item=>{
    const tr = document.createElement('tr')
    const subtotal = item.price * item.quantity
    total += subtotal
    tr.innerHTML = `<td><div class="d-flex align-items-center"><img src="${item.image_url}" style="width:60px;height:60px;object-fit:cover;margin-right:10px"><div>${item.title}</div></div></td><td>$${item.price.toFixed(2)}</td><td><input class="form-control quantity-input" data-id="${item.id}" type="number" min="1" value="${item.quantity}" style="width:90px"></td><td>$${subtotal.toFixed(2)}</td><td><button class="btn btn-sm btn-danger remove-item" data-id="${item.id}">Remove</button></td>`
    tbody.appendChild(tr)
  })
  document.getElementById('cart-total').innerText = `$${total.toFixed(2)}`
  document.querySelectorAll('.quantity-input').forEach(input=>{
    input.addEventListener('change', async function(){
      const id = this.getAttribute('data-id')
      const qty = parseInt(this.value)
      const r = await fetch('/api/cart/'+id, {method:'PUT', headers:{'Content-Type':'application/json'}, body: JSON.stringify({quantity: qty})})
      if(r.ok) loadCart()
    })
  })
  document.querySelectorAll('.remove-item').forEach(btn=>{
    btn.addEventListener('click', async function(){
      const id = this.getAttribute('data-id')
      const r = await fetch('/api/cart/'+id, {method:'DELETE'})
      if(r.ok) loadCart()
    })
  })
}
document.addEventListener('DOMContentLoaded', loadCart)
