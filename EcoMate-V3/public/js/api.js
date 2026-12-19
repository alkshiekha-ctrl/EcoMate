window.ecoApi = async function(path, method='GET', body) {
    const token=localStorage.getItem('ecoToken');
    const response=await fetch(path,{method,headers:{'Content-Type':'application/json',...(token?{Authorization:'Bearer '+token}:{})},body:body===undefined?undefined:JSON.stringify(body)});
    if(response.status===401){localStorage.removeItem('ecoToken');location.assign('login.html');throw new Error('Please log in');}
    const data=await response.json(); if(!response.ok) throw new Error(data.error||'Request failed'); return data;
};
