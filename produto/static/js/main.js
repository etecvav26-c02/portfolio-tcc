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

// ─── SECOES DA EMPRESA ───
const companySections = ['overview','pending','interns','messages'];
function showCompanySection(name) {
  companySections.forEach(s => {
    const el = document.getElementById('company-' + s);
    if (el) el.style.display = 'none';
  });
  const target = document.getElementById('company-' + name);
  if (target) target.style.display = 'block';
  document.querySelectorAll('#page-company .dash-nav-item').forEach(n => {
    n.classList.remove('active');
    if (n.getAttribute('onclick') && n.getAttribute('onclick').includes(`'${name}'`)) {
      n.classList.add('active');
    }
  });
  const titles = {
    'overview': 'Dashboard',
    'pending':  'Fila de Aprovação',
    'interns':  'Estagiários',
    'messages': 'Mensagens'
  };
  document.getElementById('company-section-title').textContent = titles[name] || '';
}

// ─── SECOES DA ESCOLA ───
const schoolSections = ['overview','audit','signature','deadlines','logs'];
function showSchoolSection(name) {
  schoolSections.forEach(s => {
    const el = document.getElementById('school-' + s);
    if (el) el.style.display = 'none';
  });
  const target = document.getElementById('school-' + name);
  if (target) target.style.display = 'block';
  document.querySelectorAll('#page-school .dash-nav-item').forEach(n => {
    n.classList.remove('active');
    if (n.getAttribute('onclick') && n.getAttribute('onclick').includes(`'${name}'`)) {
      n.classList.add('active');
    }
  });
  const titles = {
    'overview':   'Painel Geral',
    'audit':      'Auditoria',
    'signature':  'Assinatura Digital',
    'deadlines':  'Controle de Prazos',
    'logs':       'Logs'
  };
  document.getElementById('school-section-title').textContent = titles[name] || '';
}

// ─── PASSOS DE RELATORIO ───
let currentStep = 1;
function reportNextStep(step) {
  for (let i = 1; i <= 3; i++) {
    const s = document.getElementById('report-step-' + i);
    if (s) s.style.display = i === step ? 'block' : 'none';
    const btn = document.getElementById('fstep-' + i);
    if (btn) {
      btn.classList.remove('active','done');
      if (i === step) btn.classList.add('active');
      else if (i < step) btn.classList.add('done');
    }
  }
  currentStep = step;
}

// ─── ASSINATURA ───
function doSign() {
  const pad = document.getElementById('sig-pad');
  pad.classList.add('signed');
  pad.innerHTML = '<div class="sig-drawn">João Silva</div><div style="font-size:13px;color:var(--success);margin-top:4px"><i class="bi bi-shield-check-fill"></i> Assinatura válida</div>';
  const hash = 'sha256:' + Math.random().toString(36).substring(2,10) + Math.random().toString(36).substring(2,10);
  const info = document.getElementById('sig-info');
  info.style.display = 'block';
  document.getElementById('sig-hash').textContent = hash;
  document.getElementById('sig-datetime').textContent = new Date().toLocaleString('pt-BR');
  toast('🔏 Assinatura digital gerada!');
}

function sigDocument(btn) {
  btn.textContent = '✓ Assinado';
  btn.style.background = 'var(--success)';
  btn.disabled = true;
  toast('🔏 Documento assinado digitalmente!');
}


// ─── APROVAR/REJEITAR ───
function approveReport(btn) {
  const row = btn.closest('tr') || btn.closest('div[style*="border:1.5px"]');
  if (row) {
    const badge = row.querySelector('.status-badge');
    if (badge) {
      badge.className = 'status-badge approved';
      badge.innerHTML = '';
      badge.insertAdjacentText('beforeend', 'Aprovado');
    }
  }
  btn.closest('td,div').querySelectorAll('button').forEach(b => b.disabled = true);
  toast('✅ Relatório aprovado e assinado digitalmente!');
}

function schoolApprove(btn) {
  const row = btn.closest('tr');
  if (row) {
    const badge = row.querySelector('.status-badge');
    if (badge) {
      badge.className = 'status-badge approved';
      badge.textContent = 'Aprovado';
    }
    const icon = row.querySelector('.bi-hourglass-split');
    if (icon) {
      icon.className = 'bi bi-check-circle-fill';
      icon.style.color = 'var(--success)';
    }
  }
  btn.disabled = true;
  btn.textContent = 'Aprovado';
  toast('✅ Aprovação final e assinatura da escola registradas!');
}

function rejectReport(btn) {
  const row = btn.closest('tr') || btn.closest('div[style*="border:1.5px"]');
  if (row) {
    const badge = row.querySelector('.status-badge');
    if (badge) {
      badge.className = 'status-badge rejected';
      badge.innerHTML = '';
      badge.insertAdjacentText('beforeend', 'Revisão');
    }
  }
  toast('🔄 Revisão solicitada ao aluno!');
}

function submitReport() {
  const sigPad = document.getElementById('sig-pad');
  if (!sigPad.classList.contains('signed')) {
    toast('⚠️ Assine o relatório antes de enviar!');
    return;
  }
  toast('📤 Relatório enviado para aprovação da empresa!');
  setTimeout(() => showStudentSection('overview'), 1500);
}

// ─── ADICIONAR ENTRADA DIARIA ───
function addDailyEntry() {
  const container = document.getElementById('daily-entries');
  const entry = document.createElement('div');
  entry.className = 'daily-entry';
  entry.style.cssText = 'background:var(--light-bg);border-radius:12px;padding:16px;margin-bottom:12px';
  entry.innerHTML = `<div style="display:grid;grid-template-columns:130px 100px 100px 1fr;gap:12px;align-items:end">
    <div><label class="form-label-custom">Data</label><input class="auth-form-input" type="date" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Entrada</label><input class="auth-form-input" type="time" value="08:00" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Saída</label><input class="auth-form-input" type="time" value="17:00" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Atividades realizadas</label><input class="auth-form-input" type="text" placeholder="Descreva as atividades..." style="padding:10px 12px;font-size:13px"></div>
  </div>`;
  container.appendChild(entry);
}

// ─── TOAST ───
function toast(msg) {
  const ct = document.getElementById('toastCt');
  const el = document.createElement('div');
  el.className = 'toast-msg';
  el.textContent = msg;
  ct.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity .3s';
    setTimeout(() => el.remove(), 300);
  }, 3000);
}

function scrollToFeatures() {
  document.getElementById('features').scrollIntoView({ behavior: 'smooth' });
}
