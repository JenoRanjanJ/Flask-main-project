document.addEventListener('DOMContentLoaded', function(){
  const form = document.querySelector('form[action][method="post"]')
  if(form && form.querySelector('input[name="title"]')){
    form.addEventListener('submit', async function(e){
      // fallback HTML form will handle creation; admin can also use AJAX if desired
    })
  }
})
