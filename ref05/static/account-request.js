async function accountRequest(url, method='GET', body) {
 const r = await fetch(url, {method, headers:{'Content-Type':'application/json','X-Requested-With':'BuscaFederada'}, body: body ? JSON.stringify(body) : undefined});
 const data = await r.json();
 if (!r.ok) throw Error(data.detail || data.message || 'Erro de acesso');
 return data;
}
