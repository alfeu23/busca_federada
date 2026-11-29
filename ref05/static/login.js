document.getElementById('login').onsubmit=async e=>{
 e.preventDefault();const button=e.target.querySelector('button');button.disabled=true;
 try {const user=await accountRequest('/auth/login','POST',Object.fromEntries(new FormData(e.target)));location.assign(user.admin ? '/admin.html' : '/');}
 catch(error){document.getElementById('message').textContent=error.message;button.disabled=false;}
};
