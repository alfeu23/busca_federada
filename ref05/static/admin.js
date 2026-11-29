const editor=document.getElementById('editor');
const message=document.getElementById('message');
const dialog=document.getElementById('delete-dialog');
let places=[], pendingUser=null;
function showGrants(selected=[]) {
 const container=document.getElementById('grants');container.replaceChildren();
 for(const place of places.filter(p=>p.state===editor.elements.state.value)) {
  const label=document.createElement('label');label.className='check';
  const box=document.createElement('input');box.type='checkbox';box.name='grants';box.value=place.id;box.checked=selected.includes(place.id);
  label.append(box,document.createTextNode(place.name));container.append(label);
 }
}
async function loadUsers() {
 const users=await accountRequest('/admin/users');
 const list=document.getElementById('users');list.replaceChildren();
 for(const user of users) {
  const row=document.createElement('tr');
  for(const value of [user.username,user.state,user.admin?'Administrador':user.active?'Ativo':'Inativo',user.grants.map(id=>places.find(p=>p.id===id)?.name || id).join(', ') || '—']) {
   const cell=document.createElement('td');cell.textContent=value;row.append(cell);
  }
  const actions=document.createElement('td');
  if(!user.admin) {
   const edit=document.createElement('button');edit.textContent='Editar';edit.className='secondary';
   edit.onclick=()=>{editor.elements.username.value=user.username;editor.elements.password.value='';editor.elements.state.value=user.state;editor.elements.active.checked=user.active;showGrants(user.grants);editor.scrollIntoView({behavior:'smooth'});editor.elements.password.focus();};
   const remove=document.createElement('button');remove.textContent='Excluir';remove.className='danger';
   remove.onclick=()=>{pendingUser=user.username;document.getElementById('delete-description').textContent=`Excluir a conta de ${user.username}?`;dialog.showModal();};actions.append(edit,remove);
  } else actions.textContent='Conta protegida';
  row.append(actions);list.append(row);
 }
 if(!users.length) {const row=document.createElement('tr');const cell=document.createElement('td');cell.colSpan=5;cell.textContent='Nenhum usuário cadastrado.';row.append(cell);list.append(row);}
}
editor.elements.state.onchange=()=>showGrants();
document.getElementById('clear').onclick=()=>{editor.reset();showGrants();};
document.getElementById('logout').onclick=async()=>{await accountRequest('/auth/logout','POST');location.assign('/login.html');};
document.getElementById('delete-cancel').onclick=()=>dialog.close();
document.getElementById('delete-confirm').onclick=async e=>{
 e.target.disabled=true;
 try {await accountRequest('/admin/users/'+encodeURIComponent(pendingUser),'DELETE');dialog.close();message.textContent=`Usuário ${pendingUser} excluído.`;if(editor.elements.username.value===pendingUser){editor.reset();showGrants();}await loadUsers();}
 catch(error){dialog.close();message.textContent=error.message;}
 finally{e.target.disabled=false;}
};
editor.onsubmit=async e=>{
 e.preventDefault();const f=new FormData(editor);const button=editor.querySelector('button');button.disabled=true;
 try {await accountRequest('/admin/users/'+encodeURIComponent(f.get('username')),'PUT',{username:f.get('username'),password:f.get('password'),state:f.get('state'),grants:f.getAll('grants'),active:f.has('active')});message.textContent='Usuário salvo.';editor.reset();showGrants();await loadUsers();}
 catch(error){message.textContent=error.message;}
 finally{button.disabled=false;}
};
(async()=>{
 try {const me=await accountRequest('/auth/me');if(!me.admin){location.replace('/');return;}places=await accountRequest('/places');showGrants();await loadUsers();document.getElementById('admin-content').hidden=false;}
 catch(error){if(error.message==='Faça login.' || error.message==='Conta inativa.')location.replace('/login.html');else message.textContent=error.message;}
})();
