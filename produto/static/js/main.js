// ─── NAVEGACAO DE PAGINAS ───
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const page = document.getElementById(id);
  if (page) { page.classList.add('active'); window.scrollTo(0,0); }
}

function logout() {
  showPage('page-landing');
  toast('👋 Sessão encerrada com sucesso!');
}

function loginAs(role) {
  if (role === 'student') showPage('page-student');
  else if (role === 'company') showPage('page-company');
  else if (role === 'school') showPage('page-school');
}

function doLogin() {
  const role = document.getElementById('login-role').value;
  loginAs(role);
  toast('✅ Login realizado com sucesso!');
}

function toggleAuthTab(tab) {
  const loginForm = document.getElementById('form-login');
  const regForm = document.getElementById('form-register');
  const tabLogin = document.getElementById('tab-login');
  const tabReg = document.getElementById('tab-register');
  if (tab === 'login') {
    loginForm.style.display = 'block'; regForm.style.display = 'none';
    tabLogin.classList.add('active'); tabReg.classList.remove('active');
  } else {
    loginForm.style.display = 'none'; regForm.style.display = 'block';
    tabLogin.classList.remove('active'); tabReg.classList.add('active');
  }
}

// ─── SECOES DO ESTUDANTE ───
const studentSections = ['overview','new-report','signature','notifications','reports','profile'];
function showStudentSection(name) {
  studentSections.forEach(s => {
    const el = document.getElementById('student-' + s);
    if (el) el.style.display = 'none';
  });
  const target = document.getElementById('student-' + name);
  if (target) target.style.display = 'block';
  document.querySelectorAll('#page-student .dash-nav-item').forEach(n => {
    n.classList.remove('active');
    if (n.getAttribute('onclick') && n.getAttribute('onclick').includes(`'${name}'`)) {
      n.classList.add('active');
    }
  });
  const titles = {
    'overview':       'Visão Geral',
    'new-report':     'Novo Relatório',
    'signature':      'Assinatura Digital',
    'notifications':  'Notificações',
    'reports':        'Meus Relatórios',
    'profile':        'Meu Perfil'
  };
  document.getElementById('student-section-title').textContent = titles[name] || '';
}
