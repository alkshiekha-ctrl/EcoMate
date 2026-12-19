(async()=>{
const form=document.getElementById('foodForm'), list=document.getElementById('savedFoodList'), count=document.getElementById('expiryCount');
const msg=document.createElement('p'); msg.setAttribute('role','status'); (form||list).before(msg);
const fields=['foodName','category','quantity','expiryDate','reminder','expiryType'].map(id=>document.getElementById(id));
try {
 const foods=(await ecoApi('/api/foods')).filter(f=>f.status==='active');
 if(form){
 const id=new URLSearchParams(location.search).get('edit');
 if(id!==null){const f=foods.find(x=>String(x.id)===id);if(!f)throw new Error('Item unavailable'); fields[0].value=f.name;fields[1].value=f.category;fields[2].value=f.quantity;fields[3].value=f.expiryDate;fields[4].checked=f.reminder;fields[5].value=f.expiryType;document.querySelector('h1').textContent='Edit food item';}
 form.addEventListener('submit',async e=>{e.preventDefault();const b=form.querySelector('[type=submit]');b.disabled=true;try{await ecoApi('/api/foods'+(id===null?'':'/'+id),id===null?'POST':'PUT',{name:fields[0].value.trim(),category:fields[1].value,quantity:Number(fields[2].value),expiryDate:fields[3].value,reminder:fields[4].checked,expiryType:fields[5].value});location.assign('food_tracker.html');}catch(e){msg.textContent=e.message;}finally{b.disabled=false;}});
 }else{
 const today=new Date();today.setHours(0,0,0,0);count.textContent=foods.filter(f=>{const d=Math.round((new Date(f.expiryDate+'T00:00:00')-today)/86400000);return d>=0&&d<=3;}).length+' items expiring soon';
 if(!foods.length)list.textContent='No active food items.';
 for(const f of foods){const card=document.createElement('div'),h=document.createElement('h3'),p=document.createElement('p');h.textContent=f.name;p.textContent=`Expires: ${f.expiryDate} | Quantity: ${f.quantity}`;card.append(h,p);for(const [label,status] of [['Edit',null],['Mark used','eaten'],['Mark wasted','wasted']]){const b=document.createElement('button');b.type='button';b.textContent=label;b.onclick=async()=>{if(!status){location.assign('add_food.html?edit='+f.id);return;}b.disabled=true;try{await ecoApi('/api/foods/'+f.id,'PATCH',{status});location.reload();}catch(e){msg.textContent=e.message;b.disabled=false;}};card.append(b);}list.append(card);}
 }
}catch(e){msg.textContent=e.message;if(form)form.querySelector('[type=submit]').disabled=true;}
})();
