async function accountRequest(url, method='GET', body) {
 const r = await fetch(url, {method, headers:{'Content-Type':'application/json','X-Requested-With':'BuscaFederada'}, body: body ? JSON.stringify(body) : undefined});
 const data = await r.json();
 if (!r.ok) throw Error(data.detail || data.message || 'Erro de acesso');
 return data;
}

(async () => {
 try {
 const me = await accountRequest('/auth/me');
 const nav = document.createElement('nav');
 const identity = document.createElement('span'); identity.textContent = `${me.username} · ${me.admin ? 'Administrador' : me.state}`; nav.append(identity);
 const search = document.createElement('a'); search.href='/'; search.textContent='Busca'; nav.append(search);
 if(me.admin) {const link=document.createElement('a'); link.href='/admin.html'; link.textContent='Administrar usuários'; nav.append(link);}
 const logout=document.createElement('button'); logout.textContent='Sair';logout.onclick=async()=>{await accountRequest('/auth/logout','POST');location.assign('/login.html');};nav.append(logout);
 document.querySelector('header').append(nav);
 if (!document.getElementById('query')) return;
 const places = await accountRequest('/places');
 const region = document.querySelector('[name=region]');
 region.replaceChildren(new Option('Sem pista', ''));
 const scope = document.createElement('select'); scope.name='scope_place_id';
 scope.append(new Option('Todos os meus locais permitidos',''));
 for (const p of places) { region.append(new Option(p.name, p.id)); scope.append(new Option(p.name,p.id)); }
 const previous = document.querySelector('[name=scope_place_id]');
 if (previous) previous.replaceWith(scope); else { const label = document.createElement('label'); label.textContent='Escopo autorizado';label.append(scope);document.getElementById('query').prepend(label); }
 const nodes=await accountRequest('/nos'); document.getElementById('nodes').textContent=`${nodes.length} nós nos locais permitidos`;

 } catch(e) {location.replace('/login.html');}
})();
