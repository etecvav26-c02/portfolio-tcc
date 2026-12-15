// main.js - Lógica e integração da interface Estagify

let currentUser = null;
let currentInternship = null;
let schoolReportsCache = [];
let schoolInternshipsCache = [];

// ─── NAVEGACAO DE PAGINAS ───
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const page = document.getElementById(id);
  if (page) {
    page.classList.add('active');
    window.scrollTo(0, 0);
  }
}

function logout() {
  // Destrói a sessão Flask-Login (usada pelo painel admin)
  fetch('/api/session/logout', { method: 'POST' }).catch(() => {});
  api.setToken(null);
  currentUser = null;
  currentInternship = null;
  showPage('page-landing');
  toast('👋 Sessão encerrada com sucesso!');
}

function openLogin() {
  showPage('page-auth');
  toggleAuthTab('login');
}

function loginAs(role) {
  if (!api.token) {
    openLogin();
    return;
  }
  if (role === 'student') {
    showPage('page-student');
    loadStudentData();
  } else if (role === 'company') {
    showPage('page-company');
    loadCompanyData();
  } else if (role === 'school' || role === 'admin') {
    showPage('page-school');
    loadSchoolData();
  } else {
    showPage('page-landing');
  }
}

// ─── AUTENTICACAO ───
async function doLogin() {
  const email = document.getElementById('login-email')?.value?.trim();
  const password = document.getElementById('login-password')?.value;

  if (!email || !password) {
    toast('⚠️ Preencha e-mail e senha.');
    return;
  }

  const btn = document.querySelector('#form-login button');
  const originalText = btn ? btn.innerHTML : '';

  try {
    if (btn) {
      btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Entrando...';
      btn.disabled = true;
    }

    const data = await api.login(email, password);
    currentUser = data.user;
    toast('✅ Bem-vindo(a), ' + currentUser.name + '!');
    loginAs(currentUser.role);

  } catch (error) {
    toast('❌ ' + error.message);
  } finally {
    if (btn) {
      btn.innerHTML = originalText || '<i class="bi bi-box-arrow-in-right"></i> Entrar na plataforma';
      btn.disabled = false;
    }
  }
}

async function doRegister() {
  const role = document.getElementById('reg-role').value;
  const name = document.getElementById('reg-name').value;
  const email = document.getElementById('reg-email').value;
  const identifier = document.getElementById('reg-identifier').value;
  const password = document.getElementById('reg-password').value;

  if (!name || !email || !identifier || !password) {
    toast('⚠️ Preencha todos os campos!');
    return;
  }

  const btn = document.querySelector('#form-register button');
  const originalText = btn ? btn.innerHTML : '';

  try {
    if (btn) {
      btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Criando...';
      btn.disabled = true;
    }

    await api.register({
      name,
      email,
      identifier,
      password,
      role
    });

    toast('✅ Conta criada com sucesso! Faça login para continuar.');
    toggleAuthTab('login');
    const loginEmail = document.getElementById('login-email');
    if (loginEmail) loginEmail.value = email;

  } catch (error) {
    toast('❌ ' + error.message);
  } finally {
    if (btn) {
      btn.innerHTML = originalText || '<i class="bi bi-person-plus-fill"></i> Criar minha conta';
      btn.disabled = false;
    }
  }
}

function showForgotPassword() {
  const loginEmail = document.getElementById('login-email')?.value?.trim();
  const forgotEmail = document.getElementById('forgot-email');
  if (forgotEmail && loginEmail) {
    forgotEmail.value = loginEmail;
  }
  toggleAuthTab('forgot');
}

function toggleAuthTab(tab) {
  const loginForm = document.getElementById('form-login');
  const regForm = document.getElementById('form-register');
  const forgotForm = document.getElementById('form-forgot');
  const tabLogin = document.getElementById('tab-login');
  const tabReg = document.getElementById('tab-register');
  const tabsContainer = document.getElementById('auth-tabs-container');

  if (tab === 'login') {
    if (loginForm) loginForm.style.display = 'block';
    if (regForm) regForm.style.display = 'none';
    if (forgotForm) forgotForm.style.display = 'none';
    if (tabsContainer) tabsContainer.style.display = 'flex';
    if (tabLogin) tabLogin.classList.add('active');
    if (tabReg) tabReg.classList.remove('active');
  } else if (tab === 'register') {
    if (loginForm) loginForm.style.display = 'none';
    if (regForm) regForm.style.display = 'block';
    if (forgotForm) forgotForm.style.display = 'none';
    if (tabsContainer) tabsContainer.style.display = 'flex';
    if (tabLogin) tabLogin.classList.remove('active');
    if (tabReg) tabReg.classList.add('active');
    if (typeof onRegisterRoleChange === 'function') onRegisterRoleChange();
  } else if (tab === 'forgot') {
    if (loginForm) loginForm.style.display = 'none';
    if (regForm) regForm.style.display = 'none';
    if (forgotForm) forgotForm.style.display = 'block';
    if (tabsContainer) tabsContainer.style.display = 'none';
    if (tabLogin) tabLogin.classList.remove('active');
    if (tabReg) tabReg.classList.remove('active');
  }
}

async function doResetPassword() {
  const email = document.getElementById('forgot-email')?.value?.trim();
  const identifier = document.getElementById('forgot-identifier')?.value?.trim();
  const password = document.getElementById('forgot-password')?.value;
  const passwordConfirm = document.getElementById('forgot-password-confirm')?.value;

  if (!email || !identifier || !password) {
    toast('⚠️ Preencha o e-mail, RM/CNPJ e a nova senha.');
    return;
  }

  if (password.length < 6) {
    toast('⚠️ A nova senha deve ter no mínimo 6 caracteres.');
    return;
  }

  if (password !== passwordConfirm) {
    toast('⚠️ A confirmação da senha não confere com a nova senha.');
    return;
  }

  const btn = document.getElementById('btn-forgot-submit');
  const originalText = btn ? btn.innerHTML : '';

  try {
    if (btn) {
      btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Redefinindo senha...';
      btn.disabled = true;
    }

    const res = await api.resetPassword({
      email,
      identifier,
      new_password: password
    });

    toast(res.message || '✅ Senha redefinida com sucesso!');

    // Limpa campos e volta para login
    const loginEmail = document.getElementById('login-email');
    if (loginEmail) loginEmail.value = email;
    const loginPass = document.getElementById('login-password');
    if (loginPass) {
      loginPass.value = '';
    }

    const forgotPass = document.getElementById('forgot-password');
    if (forgotPass) forgotPass.value = '';
    const forgotPassConf = document.getElementById('forgot-password-confirm');
    if (forgotPassConf) forgotPassConf.value = '';

    toggleAuthTab('login');
  } catch (error) {
    toast('❌ ' + error.message);
  } finally {
    if (btn) {
      btn.innerHTML = originalText || '<i class="bi bi-key-fill"></i> Redefinir minha senha';
      btn.disabled = false;
    }
  }
}

// ─── NAVEGACAO DE SECOES ───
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
  const titleEl = document.getElementById('student-section-title');
  if (titleEl) titleEl.textContent = titles[name] || '';
}

const companySections = ['overview','pending','interns'];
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
    'interns':  'Estagiários'
  };
  const titleEl = document.getElementById('company-section-title');
  if (titleEl) titleEl.textContent = titles[name] || '';
}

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
  const titleEl = document.getElementById('school-section-title');
  if (titleEl) titleEl.textContent = titles[name] || '';
}

// ─── AUXILIARES DE STATUS E FORMATACAO ───
function formatStatusBadge(status) {
  switch (status) {
    case 'draft':
      return '<span class="status-badge draft">Rascunho</span>';
    case 'sent':
      return '<span class="status-badge pending">Aguardando Empresa</span>';
    case 'company_approved':
      return '<span class="status-badge pending">Aprovado Empresa (Aguardando Escola)</span>';
    case 'school_approved':
    case 'signed':
      return '<span class="status-badge approved">Aprovado Digitalmente</span>';
    case 'company_rejected':
    case 'school_rejected':
      return '<span class="status-badge rejected">Revisão Solicitada</span>';
    default:
      return `<span class="status-badge pending">${status}</span>`;
  }
}

function formatDate(isoStr) {
  if (!isoStr) return '--/--/----';
  const parts = isoStr.split('-');
  if (parts.length === 3) {
    return `${parts[2]}/${parts[1]}/${parts[0]}`;
  }
  return isoStr;
}

function formatPeriod(startIso, endIso) {
  if (!startIso || !endIso) return 'Período Geral';
  return `${formatDate(startIso)} a ${formatDate(endIso)}`;
}

function getInitials(name) {
  if (!name) return 'US';
  const parts = name.trim().split(' ');
  if (parts.length === 1) return parts[0].substring(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

// ─── FORMATAÇÃO CPF / CNPJ ───
function formatCpfCnpj(val) {
  if (!val) return '';
  const digits = String(val).replace(/\D/g, '');
  if (!digits) return String(val);
  if (digits.length <= 11) {
    const d = digits;
    if (d.length <= 3) return d;
    if (d.length <= 6) return d.replace(/(\d{3})(\d+)/, '$1.$2');
    if (d.length <= 9) return d.replace(/(\d{3})(\d{3})(\d+)/, '$1.$2.$3');
    return d.replace(/(\d{3})(\d{3})(\d{3})(\d{1,2})/, '$1.$2.$3-$4');
  } else {
    const d = digits.slice(0, 14);
    if (d.length <= 2) return d;
    if (d.length <= 5) return d.replace(/(\d{2})(\d+)/, '$1.$2');
    if (d.length <= 8) return d.replace(/(\d{2})(\d{3})(\d+)/, '$1.$2.$3');
    if (d.length <= 12) return d.replace(/(\d{2})(\d{3})(\d{3})(\d+)/, '$1.$2.$3/$4');
    return d.replace(/(\d{2})(\d{3})(\d{3})(\d{4})(\d{1,2})/, '$1.$2.$3/$4-$5');
  }
}

// ─── MODAL DE NOVO ESTÁGIO (VÍNCULO DO ALUNO) ───
let cachedCompanies = [];
let cachedInstitutions = [];

async function openNewInternshipModal() {
  const modal = document.getElementById('modal-new-internship');
  if (!modal) return;

  const compSelect = document.getElementById('intern-company-select');
  const instSelect = document.getElementById('intern-institution-select');
  const startDateInput = document.getElementById('intern-start-date');
  const endDateInput = document.getElementById('intern-end-date');
  const weeklyInput = document.getElementById('intern-weekly-hours');

  // Preenche datas padrão: início hoje, término em 6 meses
  const today = new Date();
  const startIso = today.toISOString().split('T')[0];
  const sixMonthsLater = new Date(today);
  sixMonthsLater.setMonth(sixMonthsLater.getMonth() + 6);
  const endIso = sixMonthsLater.toISOString().split('T')[0];

  if (startDateInput && !startDateInput.value) startDateInput.value = startIso;
  if (endDateInput && !endDateInput.value) endDateInput.value = endIso;
  if (weeklyInput && !weeklyInput.value) weeklyInput.value = '20';

  updateInternshipHoursCalc();
  modal.style.display = 'flex';

  try {
    if (compSelect) {
      compSelect.innerHTML = '<option value="">Carregando empresas cadastradas...</option>';
    }
    if (instSelect) {
      instSelect.innerHTML = '<option value="">Carregando instituições...</option>';
    }

    // Carrega empresas cadastradas
    if (compSelect) {
      try {
        const compRes = await api.getCompanies({ per_page: 100 });
        cachedCompanies = Array.isArray(compRes?.companies) ? compRes.companies : (Array.isArray(compRes) ? compRes : []);
        if (cachedCompanies.length === 0) {
          compSelect.innerHTML = '<option value="">Nenhuma empresa cadastrada no sistema</option>';
        } else {
          compSelect.innerHTML = '<option value="">Selecione a empresa concedente...</option>' +
            cachedCompanies.map(c => `
              <option value="${c.id}">${c.corporate_name}${c.trade_name ? ' (' + c.trade_name + ')' : ''} — CNPJ: ${formatCpfCnpj(c.cnpj)}</option>
            `).join('');
        }
      } catch (cErr) {
        console.error('Erro ao buscar empresas:', cErr);
        compSelect.innerHTML = '<option value="">Erro ao carregar empresas</option>';
      }
    }

    // Carrega instituições cadastradas
    if (instSelect) {
      try {
        const instRes = await api.getInstitutions();
        cachedInstitutions = Array.isArray(instRes?.institutions) ? instRes.institutions : (Array.isArray(instRes) ? instRes : []);
        if (cachedInstitutions.length === 0) {
          instSelect.innerHTML = '<option value="">Nenhuma instituição cadastrada</option>';
        } else {
          instSelect.innerHTML = cachedInstitutions.map((i, idx) => `
            <option value="${i.id}" ${idx === 0 ? 'selected' : ''}>${i.name} — CNPJ: ${formatCpfCnpj(i.cnpj)}</option>
          `).join('');
        }
      } catch (iErr) {
        console.error('Erro ao buscar instituições:', iErr);
        instSelect.innerHTML = '<option value="">Erro ao carregar instituições</option>';
      }
    }
  } catch (err) {
    console.error('Erro ao carregar opções para novo estágio:', err);
    if (compSelect && (!compSelect.value || compSelect.innerHTML.includes('Carregando'))) {
      compSelect.innerHTML = '<option value="">Erro ao carregar empresas. Tente novamente.</option>';
    }
    if (instSelect && (!instSelect.value || instSelect.innerHTML.includes('Carregando'))) {
      instSelect.innerHTML = '<option value="">Erro ao carregar instituições. Tente novamente.</option>';
    }
    toast('⚠️ Erro ao carregar empresas ou instituições.');
  }
}

function closeNewInternshipModal() {
  const modal = document.getElementById('modal-new-internship');
  if (modal) modal.style.display = 'none';
}

function updateInternshipHoursCalc() {
  const startVal = document.getElementById('intern-start-date')?.value;
  const endVal = document.getElementById('intern-end-date')?.value;
  const weeklyVal = parseInt(document.getElementById('intern-weekly-hours')?.value || '20', 10);
  const calcEl = document.getElementById('intern-total-hours-calc');

  if (!calcEl) return;
  if (!startVal || !endVal) {
    calcEl.textContent = '-- horas';
    return;
  }

  const start = new Date(startVal);
  const end = new Date(endVal);
  if (end <= start) {
    calcEl.textContent = 'Data inválida (término anterior ao início)';
    calcEl.className = 'text-danger';
    return;
  }

  const diffDays = (end - start) / (1000 * 60 * 60 * 24);
  const weeks = diffDays / 7;
  const totalHours = Math.max(1, Math.round(weeks * (weeklyVal || 20)));

  if (diffDays > 730) {
    calcEl.textContent = `${totalHours} horas (Atenção: superior a 2 anos — Art. 11 da Lei 11.788/2008)`;
    calcEl.className = 'text-warning';
    return;
  }

  if (weeklyVal > 30) {
    calcEl.textContent = `${totalHours} horas (Atenção: excede 30h/sem — Art. 10 da Lei 11.788/2008)`;
    calcEl.className = 'text-warning';
    return;
  }

  calcEl.textContent = `${totalHours} horas estimadas`;
  calcEl.className = 'text-success';
}

function renderInternshipStepper(status) {
  const container = document.getElementById('student-internship-stepper');
  if (!container) return;

  const steps = [
    { id: 'submitted', label: '1. Proposta', desc: 'Enviada' },
    { id: 'company', label: '2. Empresa', desc: 'Aprovação' },
    { id: 'school', label: '3. ETEC VAV', desc: 'Homologação' },
    { id: 'active', label: '4. Vigência', desc: 'PAdES / Ativo' }
  ];

  let currentStepIdx = 0;
  if (status === 'pending') {
    currentStepIdx = 1;
  } else if (status === 'under_review') {
    currentStepIdx = 2;
  } else if (status === 'active' || status === 'completed') {
    currentStepIdx = 3;
  } else if (status === 'rejected') {
    currentStepIdx = 1;
  }

  container.innerHTML = steps.map((s, idx) => {
    let stateClass = '';
    let iconContent = idx + 1;
    if (idx < currentStepIdx || (status === 'active' && idx === 3) || status === 'completed') {
      stateClass = 'completed';
      iconContent = '<i class="bi bi-check-lg"></i>';
    } else if (idx === currentStepIdx) {
      stateClass = (status === 'rejected') ? 'active text-danger' : 'active';
      iconContent = (status === 'rejected') ? '<i class="bi bi-x-lg"></i>' : (idx + 1);
    }
    return `
      <div class="stepper-item ${stateClass}">
        <div class="stepper-circle">${iconContent}</div>
        <div class="stepper-label">${s.label}<br><span class="text-muted" style="font-size:9px;font-weight:400">${s.desc}</span></div>
      </div>
    `;
  }).join('');
}

async function submitNewInternship() {
  const companyId = document.getElementById('intern-company-select')?.value;
  const institutionId = document.getElementById('intern-institution-select')?.value;
  const sector = document.getElementById('intern-sector')?.value?.trim();
  const startDate = document.getElementById('intern-start-date')?.value;
  const endDate = document.getElementById('intern-end-date')?.value;
  const weeklyHours = parseInt(document.getElementById('intern-weekly-hours')?.value, 10);
  const supervisorName = document.getElementById('intern-supervisor-name')?.value?.trim();
  const supervisorRole = document.getElementById('intern-supervisor-role')?.value?.trim();
  const supervisorCpf = document.getElementById('intern-supervisor-cpf')?.value?.trim();
  const observations = document.getElementById('intern-observations')?.value?.trim();

  if (!companyId) {
    toast('⚠️ Selecione a empresa concedente.');
    return;
  }
  if (!institutionId) {
    toast('⚠️ Selecione a instituição de ensino.');
    return;
  }
  if (!sector) {
    toast('⚠️ Informe a área / setor de atuação.');
    return;
  }
  if (!startDate || !endDate) {
    toast('⚠️ Informe as datas de início e término.');
    return;
  }
  if (endDate <= startDate) {
    toast('⚠️ A data de término deve ser posterior à data de início.');
    return;
  }
  if (!weeklyHours || weeklyHours <= 0) {
    toast('⚠️ A carga horária semanal deve ser maior que zero.');
    return;
  }
  if (!supervisorName) {
    toast('⚠️ Informe o nome do supervisor na empresa.');
    return;
  }
  if (!supervisorRole) {
    toast('⚠️ Informe o cargo do supervisor.');
    return;
  }

  if (weeklyHours > 30) {
    if (!confirm('Aviso de Conformidade (Lei nº 11.788/2008, Art. 10):\nA carga horária semanal informada (' + weeklyHours + 'h) ultrapassa o limite padrão de 30 horas semanais para alunos de ensino técnico.\n\nDeseja enviar mesmo assim?')) {
      return;
    }
  }

  const btn = document.getElementById('btn-submit-new-internship');
  const origHtml = btn ? btn.innerHTML : '';

  try {
    if (btn) {
      btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Enviando solicitação...';
      btn.disabled = true;
    }

    await api.createInternship({
      company_id: companyId,
      institution_id: institutionId,
      sector: sector,
      start_date: startDate,
      end_date: endDate,
      weekly_hours: weeklyHours,
      supervisor_name: supervisorName,
      supervisor_role: supervisorRole,
      supervisor_cpf: supervisorCpf,
      observations: observations
    });

    toast('🎉 Solicitação de estágio enviada com sucesso! A empresa foi notificada para aprovação.');
    closeNewInternshipModal();
    await loadStudentData();
    showStudentSection('overview');

  } catch (err) {
    toast('❌ ' + err.message);
  } finally {
    if (btn) {
      btn.innerHTML = origHtml || '<i class="bi bi-send-fill me-1"></i> Solicitar Vínculo de Estágio';
      btn.disabled = false;
    }
  }
}

// ─── INTEGRACAO DO ALUNO (STUDENT) ───
async function loadStudentData() {
  try {
    if (!currentUser) {
      const meData = await api.me();
      currentUser = meData.user;
    }

    // Atualiza cabeçalho do aluno
    const initials = getInitials(currentUser.name);
    const avatarEl = document.getElementById('student-user-avatar');
    if (avatarEl) avatarEl.textContent = initials;
    const topbarAvatar = document.getElementById('student-topbar-avatar');
    if (topbarAvatar) topbarAvatar.textContent = initials;
    const nameEl = document.getElementById('student-user-name');
    if (nameEl) nameEl.textContent = currentUser.name;
    const roleEl = document.getElementById('student-user-role');
    if (roleEl) roleEl.textContent = `Aluno · RM ${currentUser.identifier}`;
    const welcomeEl = document.getElementById('student-welcome');
    if (welcomeEl) welcomeEl.textContent = `Bem-vindo de volta, ${currentUser.name.split(' ')[0]}!`;

    // Perfil
    const profName = document.getElementById('student-profile-name');
    if (profName) profName.textContent = currentUser.name;
    const profAvatar = document.getElementById('student-profile-avatar');
    if (profAvatar) profAvatar.textContent = initials;
    const profRm = document.getElementById('student-profile-rm');
    if (profRm) profRm.value = currentUser.identifier;
    const profEmail = document.getElementById('student-profile-email');
    if (profEmail) profEmail.value = currentUser.email;

    // Busca estágios
    const internshipsData = await api.getInternships();
    const internships = internshipsData.internships || [];
    schoolInternshipsCache = internships;
    currentInternship = internships[0] || null;

    const noInternBanner = document.getElementById('student-no-internship-banner');
    const infoBox = document.getElementById('student-internship-info-box');
    const statusEl = document.getElementById('student-internship-status');

    if (currentInternship) {
      if (noInternBanner) noInternBanner.style.display = 'none';
      if (infoBox) infoBox.style.display = 'block';

      const compName = currentInternship.company_name || 'Empresa Vinculada';
      const supName = currentInternship.supervisor_name || 'Supervisor Responsável';
      const sector = currentInternship.sector || 'Desenvolvimento';

      const compEl = document.getElementById('student-internship-company');
      if (compEl) compEl.textContent = compName;
      const supEl = document.getElementById('student-internship-supervisor');
      if (supEl) supEl.textContent = `Supervisor: ${supName}`;
      const secEl = document.getElementById('student-internship-sector');
      if (secEl) secEl.textContent = `Área: ${sector}`;

      const startEl = document.getElementById('student-internship-start');
      if (startEl) startEl.textContent = formatDate(currentInternship.start_date);
      const endEl = document.getElementById('student-internship-end');
      if (endEl) endEl.textContent = formatDate(currentInternship.end_date);

      if (statusEl) {
        if (currentInternship.status === 'pending') {
          statusEl.innerHTML = '<span class="badge bg-warning text-dark"><i class="bi bi-clock me-1"></i> Aguarda Empresa</span>';
        } else if (currentInternship.status === 'under_review') {
          statusEl.innerHTML = '<span class="badge bg-info text-dark"><i class="bi bi-hourglass-split me-1"></i> Aguarda Escola</span>';
        } else if (currentInternship.status === 'active') {
          statusEl.innerHTML = '<span class="badge bg-success"><i class="bi bi-check-circle me-1"></i> Ativo</span>';
        } else if (currentInternship.status === 'rejected') {
          statusEl.innerHTML = '<span class="badge bg-danger"><i class="bi bi-x-circle me-1"></i> Recusado</span>';
        } else {
          statusEl.innerHTML = `<span class="badge bg-secondary">${currentInternship.status}</span>`;
        }
      }

      // Renderiza Stepper Tripartite do Estágio
      renderInternshipStepper(currentInternship.status);

      // Preenche form novo relatório
      const repInternId = document.getElementById('rep-internship-id');
      if (repInternId) repInternId.value = currentInternship.id;
      const repCompName = document.getElementById('rep-company-name');
      if (repCompName) repCompName.value = compName;
      const repSupName = document.getElementById('rep-supervisor-name');
      if (repSupName) repSupName.value = supName;
    } else {
      if (noInternBanner) noInternBanner.style.display = 'block';
      if (infoBox) infoBox.style.display = 'none';

      const compEl = document.getElementById('student-internship-company');
      if (compEl) compEl.textContent = 'Sem estágio vinculado';
      const supEl = document.getElementById('student-internship-supervisor');
      if (supEl) supEl.textContent = 'Supervisor: --';
      const secEl = document.getElementById('student-internship-sector');
      if (secEl) secEl.textContent = 'Área: --';
      const startEl = document.getElementById('student-internship-start');
      if (startEl) startEl.textContent = '--/--/----';
      const endEl = document.getElementById('student-internship-end');
      if (endEl) endEl.textContent = '--/--/----';
      if (statusEl) statusEl.innerHTML = '';
    }

    // Busca relatórios
    const reportsData = await api.getReports();
    const reports = reportsData.reports || [];

    // Calcula KPIs
    let approvedHours = 0;
    let pendingCount = 0;
    let signedCount = 0;

    reports.forEach(r => {
      if (r.status === 'signed' || r.status === 'school_approved') {
        approvedHours += 80; // padrão 80h/mês
        signedCount++;
      } else if (r.status === 'sent' || r.status === 'company_approved') {
        pendingCount++;
      }
    });

    const totalExpectedHours = (currentInternship && currentInternship.total_hours) ? currentInternship.total_hours : 400;
    const progressPct = Math.min(100, Math.round((approvedHours / totalExpectedHours) * 100));

    const kpiHours = document.getElementById('student-kpi-hours');
    if (kpiHours) kpiHours.textContent = `${approvedHours}h`;
    const kpiHoursSub = document.getElementById('student-kpi-hours-sub');
    if (kpiHoursSub) kpiHoursSub.innerHTML = `<i class="bi bi-arrow-up-short"></i> ${progressPct}% concluído (${totalExpectedHours}h)`;

    const kpiReports = document.getElementById('student-kpi-reports');
    if (kpiReports) kpiReports.textContent = reports.length;
    const kpiReportsSub = document.getElementById('student-kpi-reports-sub');
    if (kpiReportsSub) kpiReportsSub.innerHTML = `<i class="bi bi-arrow-up-short"></i> ${signedCount} homologados`;

    const kpiPending = document.getElementById('student-kpi-pending');
    if (kpiPending) kpiPending.textContent = pendingCount;
    const kpiSigs = document.getElementById('student-kpi-signatures');
    if (kpiSigs) kpiSigs.textContent = `${signedCount}/${reports.length}`;

    const progPctText = document.getElementById('student-progress-pct');
    if (progPctText) progPctText.textContent = `${progressPct}%`;
    const progBar = document.getElementById('student-progress-bar');
    if (progBar) progBar.style.width = `${progressPct}%`;
    const ringFill = document.getElementById('student-ring-fill');
    if (ringFill) {
      const offset = 402.12 - (402.12 * progressPct) / 100;
      ringFill.setAttribute('stroke-dashoffset', offset);
    }

    // Renderiza tabela recente (Overview)
    const recentTbody = document.getElementById('student-recent-reports-tbody');
    if (recentTbody) {
      if (reports.length === 0) {
        recentTbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--muted);padding:20px">Nenhum relatório encontrado.</td></tr>';
      } else {
        recentTbody.innerHTML = reports.slice(0, 4).map(r => `
          <tr>
            <td>
              <div style="font-weight:600">${formatPeriod(r.period_start, r.period_end)}</div>
              <div style="font-size:12px;color:var(--muted)">Tipo: ${r.report_type}</div>
            </td>
            <td><strong>80h</strong></td>
            <td>${formatStatusBadge(r.status)}</td>
            <td>
              <div style="display:flex;align-items:center;gap:6px">
                <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="font-size:11px;padding:4px 8px" title="Consultar PDF"><i class="bi bi-file-earmark-pdf"></i> Ver PDF</button>
                ${(r.status === 'signed' || r.status === 'school_approved')
                  ? `<button class="btn-primary-sm" onclick="downloadReport('${r.id}')" style="font-size:11px;padding:4px 8px" title="Baixar PDF"><i class="bi bi-download"></i></button>`
                  : (r.status === 'draft' || r.status === 'company_rejected' || r.status === 'school_rejected')
                    ? `<button class="btn-primary-sm" onclick="showStudentSection('new-report')" style="font-size:11px;padding:4px 8px;background:var(--warning)" title="Editar"><i class="bi bi-pencil"></i></button>`
                    : ''}
              </div>
            </td>
          </tr>
        `).join('');
      }
    }

    // Renderiza tabela Meus Relatórios
    const allTbody = document.getElementById('student-all-reports-tbody');
    if (allTbody) {
      if (reports.length === 0) {
        allTbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--muted);padding:20px">Nenhum relatório cadastrado até o momento.</td></tr>';
      } else {
        allTbody.innerHTML = reports.map(r => `
          <tr>
            <td><strong>${formatPeriod(r.period_start, r.period_end)}</strong></td>
            <td>${r.company_name || 'TechCorp'}</td>
            <td>${r.report_type}</td>
            <td>80h</td>
            <td>${formatStatusBadge(r.status)}</td>
            <td>
              <div style="display:flex;align-items:center;gap:6px">
                <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="font-size:12px;padding:5px 10px" title="Consultar PDF"><i class="bi bi-file-earmark-pdf me-1"></i> Ver PDF</button>
                ${(r.status === 'signed' || r.status === 'school_approved')
                  ? `<button class="btn-primary-sm" onclick="downloadReport('${r.id}')" style="font-size:12px;padding:5px 12px"><i class="bi bi-download me-1"></i> Baixar</button>`
                  : `<span style="font-size:12px;color:var(--muted);padding:4px"><i class="bi bi-clock-history"></i> Em fluxo</span>`}
              </div>
            </td>
          </tr>
        `).join('');
      }
    }

    // Renderiza Assinaturas Digitais do Aluno
    const sigList = document.getElementById('student-pending-signatures-list');
    if (sigList) {
      if (reports.length === 0) {
        sigList.innerHTML = '<div style="text-align:center;color:var(--muted);padding:20px">Nenhum documento aguardando assinatura.</div>';
      } else {
        sigList.innerHTML = reports.map(r => {
          const isSigned = (r.status === 'signed' || r.status === 'school_approved');
          const canStudentSign = (r.status === 'draft' || r.status === 'company_rejected' || r.status === 'school_rejected');
          return `
            <div style="display:flex;align-items:center;gap:16px;padding:16px;background:${isSigned ? '#ECFDF5' : 'var(--light-bg)'};border-radius:12px;border:1.5px solid ${isSigned ? 'rgba(16,185,129,.3)' : 'var(--border)'}">
              <div style="width:44px;height:44px;background:${isSigned ? '#D1FAE5' : '#EFF6FF'};border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;color:${isSigned ? 'var(--success)' : 'var(--sky)'};flex-shrink:0">
                <i class="bi ${isSigned ? 'bi-file-earmark-check-fill' : 'bi-file-earmark-text-fill'}"></i>
              </div>
              <div style="flex:1">
                <div style="font-weight:700;color:var(--navy)">Relatório ${r.report_type} — ${formatPeriod(r.period_start, r.period_end)}</div>
                <div style="font-size:13px;color:${isSigned ? 'var(--success)' : 'var(--muted)'}">
                  ${isSigned ? '✓ Documento homologado e assinado digitalmente' : `Status atual: ${r.status}`}
                </div>
              </div>
              <div style="display:flex;align-items:center;gap:8px">
                <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="padding:6px 12px;font-size:13px"><i class="bi bi-file-earmark-pdf me-1"></i> Consultar PDF</button>
                ${canStudentSign ? `<button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'student')" style="background:var(--navy);padding:6px 14px;font-size:13px"><i class="bi bi-pen-fill me-1"></i> Revisar e Assinar</button>` : ''}
                ${isSigned ? `<button class="btn-primary-sm" onclick="downloadReport('${r.id}')" style="background:var(--success);padding:6px 14px;font-size:13px"><i class="bi bi-download me-1"></i> Baixar PDF</button>` : ''}
              </div>
            </div>
          `;
        }).join('');
      }
    }

  } catch (error) {
    console.error('Erro ao carregar dados do aluno:', error);
  }
}

// ─── PASSOS DE RELATORIO ───
// ─── PASSOS DE RELATORIO E ASSINATURA DIGITAL DO ALUNO ───
let currentStep = 1;
let currentReviewReportId = null;
let currentReviewRole = null;

function reportNextStep(step) {
  if (step === 3) {
    // Preenche campos de assinatura do aluno
    const sName = currentUser ? currentUser.name : '';
    const sCpf = (currentUser && currentUser.identifier) ? currentUser.identifier : '';

    const nameInput = document.getElementById('student-signer-name');
    if (nameInput && !nameInput.value) nameInput.value = sName;
    const cpfInput = document.getElementById('student-signer-cpf');
    if (cpfInput && !cpfInput.value) cpfInput.value = formatMaskValue(sCpf, 'cpf');
    const courseInput = document.getElementById('student-signer-course');
    if (courseInput && !courseInput.value) courseInput.value = 'Técnico em Informática para Internet';
    const dateInput = document.getElementById('student-signer-date');
    if (dateInput) dateInput.value = new Date().toLocaleDateString('pt-BR');

    const declBox = document.getElementById('student-confirm-declaration');
    if (declBox) declBox.checked = false;
  }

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

// Consulta prévia do PDF do relatório pelo Aluno em tempo de preenchimento
async function previewCurrentDraftReport() {
  let internshipId = document.getElementById('rep-internship-id')?.value;
  if (!internshipId && currentInternship) {
    internshipId = currentInternship.id;
  }
  if (!internshipId) {
    toast('⚠️ Estágio não identificado para gerar o relatório.');
    return;
  }

  const reportType = document.getElementById('rep-type')?.value || 'partial';
  const periodStart = document.getElementById('rep-start')?.value || null;
  const periodEnd = document.getElementById('rep-end')?.value || null;
  const summary = document.getElementById('rep-summary')?.value || 'Atividades de estágio';

  const dailyEntries = [];
  document.querySelectorAll('#daily-entries .daily-entry').forEach(row => {
    const dDate = row.querySelector('.daily-date')?.value;
    const dEntry = row.querySelector('.daily-entry-time')?.value;
    const dExit = row.querySelector('.daily-exit-time')?.value;
    const dAct = row.querySelector('.daily-act')?.value || 'Atividades regulares';
    if (dDate) {
      dailyEntries.push({
        entry_date: dDate,
        entry_time: dEntry || '08:00',
        exit_time: dExit || '17:00',
        hours_worked: 8,
        activities: dAct
      });
    }
  });

  const modal = document.getElementById('pdf-viewer-modal');
  const iframe = document.getElementById('pdf-viewer-frame');
  const titleEl = document.getElementById('pdf-viewer-title');
  const loadingEl = document.getElementById('pdf-viewer-loading');
  const footerEl = document.getElementById('pdf-viewer-footer');
  const downloadBtn = document.getElementById('pdf-viewer-download');

  if (!modal || !iframe) return;

  modal.style.display = 'flex';
  if (footerEl) footerEl.style.display = 'none';
  if (loadingEl) loadingEl.style.display = 'flex';
  iframe.style.display = 'none';
  if (titleEl) titleEl.textContent = 'Prévia do Documento Oficial (Antes do Envio)';

  try {
    const studentName = document.getElementById('student-signer-name')?.value.trim() || (currentUser ? currentUser.name : 'Aluno');
    const studentCpf = document.getElementById('student-signer-cpf')?.value.trim() || (currentUser ? currentUser.identifier : '');
    const studentCourse = document.getElementById('student-signer-course')?.value.trim() || 'Técnico em Informática para Internet';
    const studentObs = document.getElementById('student-signer-obs')?.value.trim() || '';

    const blob = await api.previewDraftReportBlob({
      internship_id: internshipId,
      report_type: reportType,
      period_start: periodStart,
      period_end: periodEnd,
      activities_summary: summary,
      student_name: studentName,
      student_cpf: studentCpf,
      course: studentCourse,
      observations: studentObs,
      daily_entries: dailyEntries
    });
    const blobUrl = URL.createObjectURL(blob);
    iframe.src = blobUrl;
    if (downloadBtn) {
      downloadBtn.onclick = () => {
        const a = document.createElement('a');
        a.href = blobUrl;
        a.download = `previa_relatorio_${reportType}.pdf`;
        a.click();
      };
    }
    if (loadingEl) loadingEl.style.display = 'none';
    iframe.style.display = 'block';
  } catch (err) {
    toast('❌ ' + err.message);
    closePdfViewer();
  }
}

function addDailyEntry() {
  const container = document.getElementById('daily-entries');
  if (!container) return;
  const today = new Date().toISOString().split('T')[0];
  const entry = document.createElement('div');
  entry.className = 'daily-entry';
  entry.style.cssText = 'background:var(--light-bg);border-radius:12px;padding:16px;margin-bottom:12px';
  entry.innerHTML = `<div style="display:grid;grid-template-columns:130px 100px 100px 1fr 40px;gap:12px;align-items:end">
    <div><label class="form-label-custom">Data</label><input class="auth-form-input daily-date" type="date" value="${today}" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Entrada</label><input class="auth-form-input daily-entry-time" type="time" value="08:00" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Saída</label><input class="auth-form-input daily-exit-time" type="time" value="17:00" style="padding:10px 12px;font-size:13px"></div>
    <div><label class="form-label-custom">Atividades realizadas</label><input class="auth-form-input daily-act" type="text" placeholder="Descreva as atividades..." style="padding:10px 12px;font-size:13px"></div>
    <div><button onclick="this.closest('.daily-entry').remove()" class="btn-danger-sm" style="padding:8px 10px;height:42px" title="Remover"><i class="bi bi-trash"></i></button></div>
  </div>`;
  container.appendChild(entry);
}

async function submitReport() {
  const studentName = document.getElementById('student-signer-name')?.value.trim();
  const studentCpf = document.getElementById('student-signer-cpf')?.value.trim();
  const studentCourse = document.getElementById('student-signer-course')?.value.trim();
  const studentObs = document.getElementById('student-signer-obs')?.value.trim();

  if (!studentName) {
    toast('⚠️ Informe o seu Nome Completo para assinar.');
    return;
  }
  if (!studentCpf) {
    toast('⚠️ Informe o seu CPF para assinar.');
    return;
  }

  const confirmCheck = document.getElementById('student-confirm-declaration');
  if (confirmCheck && !confirmCheck.checked) {
    toast('⚠️ É obrigatório assinalar a declaração de veracidade para assinar digitalmente.');
    return;
  }

  let internshipId = document.getElementById('rep-internship-id')?.value;
  if (!internshipId && currentInternship) {
    internshipId = currentInternship.id;
  }

  if (!internshipId) {
    toast('⚠️ Nenhum estágio ativo encontrado para vincular o relatório.');
    return;
  }

  const reportType = document.getElementById('rep-type')?.value || 'partial';
  const periodStart = document.getElementById('rep-start')?.value || null;
  const periodEnd = document.getElementById('rep-end')?.value || null;
  const summary = document.getElementById('rep-summary')?.value || 'Atividades de estágio';

  // Coleta entradas diárias
  const dailyEntries = [];
  document.querySelectorAll('#daily-entries .daily-entry').forEach(row => {
    const dDate = row.querySelector('.daily-date')?.value;
    const dEntry = row.querySelector('.daily-entry-time')?.value;
    const dExit = row.querySelector('.daily-exit-time')?.value;
    const dAct = row.querySelector('.daily-act')?.value || 'Atividades regulares';
    if (dDate) {
      dailyEntries.push({
        entry_date: dDate,
        entry_time: dEntry || '08:00',
        exit_time: dExit || '17:00',
        hours_worked: 8,
        activities: dAct
      });
    }
  });

  const btn = document.getElementById('btn-submit-report');
  const origText = btn ? btn.innerHTML : '';

  try {
    if (btn) {
      btn.innerHTML = '<i class="bi bi-hourglass-split"></i> Emitindo assinatura e enviando...';
      btn.disabled = true;
    }

    // 1. Cria o rascunho de relatório
    const created = await api.createReport({
      internship_id: internshipId,
      report_type: reportType,
      period_start: periodStart,
      period_end: periodEnd,
      activities_summary: summary,
      observations: studentObs,
      daily_entries: dailyEntries
    });

    const reportId = created.report.id;

    // 2. Envia para a empresa (submit) com a assinatura registrada e dados confirmados do aluno
    await api.submitReport(reportId, {
      student_name: studentName,
      student_cpf: studentCpf,
      course: studentCourse,
      observations: studentObs
    });

    toast('🔏 Relatório assinado digitalmente e enviado com sucesso para a empresa!');

    reportNextStep(1);
    await loadStudentData();
    showStudentSection('overview');

  } catch (error) {
    toast('❌ ' + error.message);
  } finally {
    if (btn) {
      btn.innerHTML = origText || '<i class="bi bi-shield-lock-fill me-1"></i> Confirmar Assinatura e Enviar';
      btn.disabled = false;
    }
  }
}

async function downloadReport(reportId) {
  try {
    toast('⏳ Baixando PDF...');
    await api.downloadReportPdf(reportId, `relatorio_estagify_${reportId.substring(0, 8)}.pdf`);
    toast('✅ Download concluído!');
  } catch (error) {
    toast('❌ ' + error.message);
  }
}

// Visualizador simples (apenas consulta e download)
async function previewReport(reportId, title = 'Visualização do Relatório') {
  const modal = document.getElementById('pdf-viewer-modal');
  const iframe = document.getElementById('pdf-viewer-frame');
  const titleEl = document.getElementById('pdf-viewer-title');
  const downloadBtn = document.getElementById('pdf-viewer-download');
  const loadingEl = document.getElementById('pdf-viewer-loading');
  const footerEl = document.getElementById('pdf-viewer-footer');

  if (!modal || !iframe) return;

  modal.style.display = 'flex';
  if (footerEl) footerEl.style.display = 'none';
  if (loadingEl) loadingEl.style.display = 'flex';
  iframe.style.display = 'none';
  if (titleEl) titleEl.textContent = title;
  if (downloadBtn) {
    downloadBtn.onclick = () => downloadReport(reportId);
  }

  try {
    toast('📄 Carregando documento oficial...');
    const blob = await api.getReportPdfBlob(reportId);
    const blobUrl = URL.createObjectURL(blob);
    iframe.src = blobUrl;
    if (loadingEl) loadingEl.style.display = 'none';
    iframe.style.display = 'block';
  } catch (err) {
    toast('❌ ' + err.message);
    closePdfViewer();
  }
}

// Modal Integrado: Consulta obrigatória do PDF antes de Assinar/Aprovar ou Rejeitar (Empresa e Escola)
async function openReviewAndSignModal(reportId, role) {
  currentReviewReportId = reportId;
  currentReviewRole = role;

  const modal = document.getElementById('pdf-viewer-modal');
  const iframe = document.getElementById('pdf-viewer-frame');
  const titleEl = document.getElementById('pdf-viewer-title');
  const loadingEl = document.getElementById('pdf-viewer-loading');
  const footerEl = document.getElementById('pdf-viewer-footer');
  const signInputs = document.getElementById('pdf-sign-inputs');
  const downloadBtn = document.getElementById('pdf-viewer-download');

  const btnSign = document.getElementById('pdf-btn-sign');
  const btnReject = document.getElementById('pdf-btn-reject');
  const confirmBox = document.getElementById('pdf-signer-confirm');
  const confirmText = document.getElementById('pdf-signer-confirm-text');

  const nameInput = document.getElementById('pdf-signer-name');
  const cpfInput = document.getElementById('pdf-signer-cpf');
  const roleInput = document.getElementById('pdf-signer-role');
  const notesInput = document.getElementById('pdf-signer-notes');

  const nameLabel = document.getElementById('pdf-signer-name-label');
  const cpfLabel = document.getElementById('pdf-signer-cpf-label');
  const roleLabel = document.getElementById('pdf-signer-role-label');

  if (!modal || !iframe) return;

  modal.style.display = 'flex';
  if (loadingEl) loadingEl.style.display = 'flex';
  iframe.style.display = 'none';

  if (downloadBtn) {
    downloadBtn.onclick = () => downloadReport(reportId);
  }

  // Configura layout de assinatura context-aware
  if (footerEl) footerEl.style.display = 'flex';
  if (signInputs) signInputs.style.display = 'block';
  if (btnSign) btnSign.style.display = 'inline-flex';
  if (btnReject) btnReject.style.display = 'inline-flex';
  if (confirmBox) confirmBox.checked = false;
  if (notesInput) notesInput.value = '';

  if (role === 'company') {
    if (titleEl) titleEl.textContent = 'Consulta e Assinatura Digital do Supervisor (Empresa)';
    if (nameLabel) nameLabel.textContent = 'Nome do Supervisor(a)';
    if (cpfLabel) cpfLabel.textContent = 'CPF do Supervisor(a)';
    if (roleLabel) roleLabel.textContent = 'Cargo / Função na Empresa';

    if (nameInput) nameInput.value = (currentInternship && currentInternship.supervisor_name) || (currentUser ? currentUser.name : '');
    if (cpfInput) cpfInput.value = formatMaskValue((currentInternship && currentInternship.supervisor_cpf) || '', 'cpf');
    if (roleInput) roleInput.value = (currentInternship && currentInternship.supervisor_role) || 'Supervisor(a) de Estágio';

    if (confirmText) confirmText.textContent = 'Declaro sob as penas da lei que revisei o relatório em PDF acima e atesto a veracidade das atividades e cumprimento da carga horária informada.';
    if (btnSign) btnSign.innerHTML = '<i class="bi bi-pen-fill me-1"></i> Assinar e Aprovar Relatório';
  } else if (role === 'school') {
    if (titleEl) titleEl.textContent = 'Consulta e Homologação Digital (Escola / Coordenação)';
    if (nameLabel) nameLabel.textContent = 'Nome do Responsável Escolar';
    if (cpfLabel) cpfLabel.textContent = 'CPF / Matrícula do Responsável';
    if (roleLabel) roleLabel.textContent = 'Função na Instituição de Ensino';

    if (nameInput) nameInput.value = (currentUser ? currentUser.name : 'Coordenador(a) de Estágios');
    if (cpfInput) cpfInput.value = formatMaskValue((currentUser && currentUser.identifier) || '', 'cpf-cnpj');
    if (roleInput) roleInput.value = 'Coordenador(a) de Estágios';

    if (confirmText) confirmText.textContent = 'Homologo este relatório de estágio e autorizo a emissão de certificação digital PAdES / ICP-Brasil no documento oficial.';
    if (btnSign) btnSign.innerHTML = '<i class="bi bi-shield-check me-1"></i> Homologar e Emitir Certificação';
  } else if (role === 'student') {
    if (titleEl) titleEl.textContent = 'Consulta e Assinatura Digital do Aluno(a)';
    if (nameLabel) nameLabel.textContent = 'Nome Completo do Aluno(a)';
    if (cpfLabel) cpfLabel.textContent = 'CPF / Documento do Aluno(a)';
    if (roleLabel) roleLabel.textContent = 'Curso / Habilitação Profissional';

    if (nameInput) nameInput.value = (currentUser ? currentUser.name : '');
    if (cpfInput) cpfInput.value = formatMaskValue((currentUser && currentUser.identifier) || '', 'cpf');
    if (roleInput) roleInput.value = 'Técnico em Informática para Internet';

    if (confirmText) confirmText.textContent = 'Declaro sob as penas da lei que revisei o relatório em PDF acima e atesto a veracidade das atividades e cumprimento da carga horária informada.';
    if (btnSign) btnSign.innerHTML = '<i class="bi bi-pen-fill me-1"></i> Assinar e Enviar Relatório';
    if (btnReject) btnReject.style.display = 'none';
  }

  try {
    toast('📄 Carregando documento para análise e assinatura...');
    const blob = await api.getReportPdfBlob(reportId);
    const blobUrl = URL.createObjectURL(blob);
    iframe.src = blobUrl;
    if (loadingEl) loadingEl.style.display = 'none';
    iframe.style.display = 'block';
  } catch (err) {
    toast('❌ ' + err.message);
    closePdfViewer();
  }
}

async function handlePdfSignAction() {
  if (!currentReviewReportId) return;

  const confirmBox = document.getElementById('pdf-signer-confirm');
  if (confirmBox && !confirmBox.checked) {
    toast('⚠️ Marque a caixa de confirmação declarando que consultou o documento antes de assinar!');
    return;
  }

  const nameVal = document.getElementById('pdf-signer-name')?.value.trim();
  const cpfVal = document.getElementById('pdf-signer-cpf')?.value.trim();
  const roleVal = document.getElementById('pdf-signer-role')?.value.trim();
  const notesVal = document.getElementById('pdf-signer-notes')?.value.trim();

  if (!nameVal) {
    toast('⚠️ Informe o nome do signatário.');
    return;
  }

  const btnSign = document.getElementById('pdf-btn-sign');
  const origHtml = btnSign ? btnSign.innerHTML : '';

  try {
    if (btnSign) {
      btnSign.innerHTML = '<i class="bi bi-hourglass-split"></i> Aplicando certificação digital...';
      btnSign.disabled = true;
    }

    if (currentReviewRole === 'student') {
      await api.submitReport(currentReviewReportId, {
        student_name: nameVal,
        student_cpf: cpfVal,
        course: roleVal,
        observations: notesVal
      });
      toast('✅ Relatório assinado digitalmente e enviado para a empresa com sucesso!');
      closePdfViewer();
      await loadStudentData();
      return;
    }

    const extraData = {};
    if (currentReviewRole === 'company') {
      extraData.supervisor_name = nameVal;
      extraData.supervisor_cpf = cpfVal;
      extraData.supervisor_role = roleVal;
    } else if (currentReviewRole === 'school') {
      extraData.school_responsible_name = nameVal;
      extraData.school_responsible_cpf = cpfVal;
    }

    await api.approveReport(currentReviewReportId, notesVal, extraData);

    toast(currentReviewRole === 'school'
      ? '✅ Relatório homologado com certificação digital gerada com sucesso!'
      : '✅ Relatório assinado e aprovado pela empresa com sucesso!');

    closePdfViewer();

    if (currentReviewRole === 'company') {
      await loadCompanyData();
    } else if (currentReviewRole === 'school') {
      await loadSchoolData();
    }

  } catch (err) {
    toast('❌ ' + err.message);
  } finally {
    if (btnSign) {
      btnSign.innerHTML = origHtml;
      btnSign.disabled = false;
    }
  }
}

async function handlePdfRejectAction() {
  if (!currentReviewReportId) return;

  let notesVal = document.getElementById('pdf-signer-notes')?.value.trim();
  if (!notesVal) {
    notesVal = prompt('Informe o motivo ou as correções necessárias para o estagiário:');
    if (!notesVal) {
      toast('⚠️ Ação cancelada. É necessário informar o motivo da revisão.');
      return;
    }
  }

  const btnReject = document.getElementById('pdf-btn-reject');
  const origHtml = btnReject ? btnReject.innerHTML : '';

  try {
    if (btnReject) {
      btnReject.innerHTML = '<i class="bi bi-hourglass-split"></i> Devolvendo...';
      btnReject.disabled = true;
    }

    await api.rejectReport(currentReviewReportId, notesVal);
    toast('⚠️ Relatório devolvido ao aluno para ajustes.');
    closePdfViewer();

    if (currentReviewRole === 'company') {
      await loadCompanyData();
    } else if (currentReviewRole === 'school') {
      await loadSchoolData();
    }
  } catch (err) {
    toast('❌ ' + err.message);
  } finally {
    if (btnReject) {
      btnReject.innerHTML = origHtml;
      btnReject.disabled = false;
    }
  }
}

function closePdfViewer() {
  const modal = document.getElementById('pdf-viewer-modal');
  const iframe = document.getElementById('pdf-viewer-frame');
  const footerEl = document.getElementById('pdf-viewer-footer');
  const container = modal?.querySelector('.pdf-modal-container');
  const fsIcon = document.getElementById('pdf-fullscreen-icon');
  currentReviewReportId = null;
  currentReviewRole = null;

  if (iframe && iframe.src) {
    try {
      URL.revokeObjectURL(iframe.src);
    } catch (e) {}
    iframe.src = 'about:blank';
  }
  if (footerEl) footerEl.style.display = 'none';
  if (modal) {
    modal.style.display = 'none';
    modal.classList.remove('fullscreen-backdrop');
  }
  if (container) container.classList.remove('fullscreen');
  if (fsIcon) {
    fsIcon.classList.remove('bi-fullscreen-exit');
    fsIcon.classList.add('bi-arrows-fullscreen');
  }
}

function togglePdfFullscreen() {
  const modal = document.getElementById('pdf-viewer-modal');
  const container = modal?.querySelector('.pdf-modal-container');
  const fsIcon = document.getElementById('pdf-fullscreen-icon');
  if (!container) return;
  const isFs = container.classList.toggle('fullscreen');
  if (modal) modal.classList.toggle('fullscreen-backdrop', isFs);
  if (fsIcon) {
    if (isFs) {
      fsIcon.classList.remove('bi-arrows-fullscreen');
      fsIcon.classList.add('bi-fullscreen-exit');
    } else {
      fsIcon.classList.remove('bi-fullscreen-exit');
      fsIcon.classList.add('bi-arrows-fullscreen');
    }
  }
}

// ─── INTEGRACAO DA EMPRESA (COMPANY) ───
async function loadCompanyData() {
  try {
    if (!currentUser) {
      const meData = await api.me();
      currentUser = meData.user;
    }

    const initials = getInitials(currentUser.name);
    const userAvatar = document.getElementById('company-user-avatar');
    if (userAvatar) userAvatar.textContent = initials;
    const topAvatar = document.getElementById('company-topbar-avatar');
    if (topAvatar) topAvatar.textContent = initials;
    const userName = document.getElementById('company-user-name');
    if (userName) userName.textContent = currentUser.name;

    // Busca relatórios
    const reportsData = await api.getReports();
    const reports = reportsData.reports || [];

    // Busca estagiários da empresa
    const internshipsData = await api.getInternships();
    const internships = internshipsData.internships || [];

    // Busca solicitações de estágio pendentes de aprovação da empresa
    let pendingInternships = [];
    try {
      const pData = await api.getPendingInternships();
      pendingInternships = pData.internships || [];
    } catch (e) {
      console.warn('Erro ao buscar propostas pendentes:', e);
    }

    const pendingReports = reports.filter(r => r.status === 'sent');
    const approvedReports = reports.filter(r => r.status === 'company_approved' || r.status === 'signed' || r.status === 'school_approved');
    const signedReports = reports.filter(r => r.status === 'signed' || r.status === 'school_approved');

    // Atualiza KPIs
    const kpiInterns = document.getElementById('company-kpi-interns');
    if (kpiInterns) kpiInterns.textContent = internships.length;
    const kpiPending = document.getElementById('company-kpi-pending');
    if (kpiPending) kpiPending.textContent = pendingReports.length + pendingInternships.length;
    const kpiApproved = document.getElementById('company-kpi-approved');
    if (kpiApproved) kpiApproved.textContent = approvedReports.length;
    const kpiSigs = document.getElementById('company-kpi-signatures');
    if (kpiSigs) kpiSigs.textContent = signedReports.length;

    // Atualiza Badge
    const pendingBadge = document.getElementById('company-pending-badge');
    if (pendingBadge) pendingBadge.textContent = pendingReports.length + pendingInternships.length;

    // Renderiza novas solicitações de estágio pendentes (Overview)
    const pCard = document.getElementById('company-pending-internships-card');
    const pList = document.getElementById('company-pending-internships-tbody');
    const pBadge = document.getElementById('company-internships-badge');
    const pFullWrapper = document.getElementById('company-pending-internships-wrapper');
    const pFullList = document.getElementById('company-pending-internships-full');

    if (pBadge) pBadge.textContent = pendingInternships.length;

    const renderPendingItem = (i) => `
      <div style="background:#fff;border:1.5px solid var(--border);border-left:4px solid var(--warning);border-radius:var(--radius-md);padding:18px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap">
        <div style="display:flex;align-items:center;gap:14px">
          <div class="avatar-sm" style="width:44px;height:44px;font-size:16px;background:linear-gradient(135deg,var(--sky),var(--blue))">${getInitials(i.student_name || 'Aluno')}</div>
          <div>
            <div style="font-weight:700;color:var(--navy);font-size:15px">${i.student_name || 'Aluno'} <span style="font-size:12px;color:var(--muted);font-weight:normal">(RM ${i.student_identifier || '--'})</span></div>
            <div style="font-size:13px;color:var(--muted)">Instituição: <strong>${i.institution_name || 'Instituição de Ensino'}</strong> · Área: <strong>${i.sector || 'Geral'}</strong></div>
            <div style="font-size:12px;color:var(--muted);margin-top:2px">Período: ${formatDate(i.start_date)} a ${formatDate(i.end_date)} · ${i.weekly_hours || 20}h/sem (${i.total_hours || '--'}h estimadas)</div>
            ${i.supervisor_name ? `<div style="font-size:12px;color:var(--muted)">Supervisor indicado: <strong>${i.supervisor_name}</strong> (${i.supervisor_role || 'Supervisor'})</div>` : ''}
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <button class="btn-primary-sm" onclick="companyApproveInternship('${i.id}')" style="background:var(--success);border-color:var(--success);padding:8px 16px;font-size:13px"><i class="bi bi-check2-circle me-1"></i> Aprovar Vínculo</button>
          <button class="btn-danger-sm" onclick="companyRejectInternship('${i.id}')" style="padding:8px 14px;font-size:13px"><i class="bi bi-x-circle me-1"></i> Recusar</button>
        </div>
      </div>
    `;

    if (pCard && pList) {
      if (pendingInternships.length > 0) {
        pCard.style.display = 'block';
        pList.innerHTML = pendingInternships.map(renderPendingItem).join('');
      } else {
        pCard.style.display = 'none';
        pList.innerHTML = '';
      }
    }

    if (pFullWrapper && pFullList) {
      if (pendingInternships.length > 0) {
        pFullWrapper.style.display = 'block';
        pFullList.innerHTML = pendingInternships.map(renderPendingItem).join('');
      } else {
        pFullWrapper.style.display = 'none';
        pFullList.innerHTML = '';
      }
    }

    // Atualiza tabela recente de aprovação de relatórios (Overview)
    const recentTbody = document.getElementById('company-recent-reports-tbody');
    if (recentTbody) {
      if (pendingReports.length === 0) {
        recentTbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--muted);padding:20px">Nenhum relatório aguardando aprovação.</td></tr>';
      } else {
        recentTbody.innerHTML = pendingReports.slice(0, 5).map(r => `
          <tr>
            <td>
              <div style="display:flex;align-items:center;gap:10px">
                <div class="avatar-sm">${getInitials(r.student_name || 'Aluno')}</div>
                <div>
                  <div style="font-weight:600">${r.student_name || 'Aluno'}</div>
                  <div style="font-size:12px;color:var(--muted)">RM ${r.student_identifier || '--'}</div>
                </div>
              </div>
            </td>
            <td>${formatPeriod(r.period_start, r.period_end)}</td>
            <td>80h</td>
            <td>${formatStatusBadge(r.status)}</td>
            <td>
              <div style="display:flex;align-items:center;gap:6px">
                <button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'company')" style="background:var(--blue);font-size:12px;padding:6px 12px"><i class="bi bi-file-earmark-check-fill me-1"></i> Consultar e Assinar</button>
                <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="font-size:12px;padding:6px 10px" title="Apenas Ver PDF"><i class="bi bi-eye"></i></button>
              </div>
            </td>
          </tr>
        `).join('');
      }
    }

    // Atualiza Fila de Aprovação (Cards de Relatórios)
    const pendingList = document.getElementById('company-pending-list');
    if (pendingList) {
      if (pendingReports.length === 0) {
        pendingList.innerHTML = '<div style="text-align:center;color:var(--muted);padding:30px;background:#fff;border-radius:12px;border:1.5px solid var(--border)">Nenhum relatório aguardando aprovação da empresa no momento.</div>';
      } else {
        pendingList.innerHTML = pendingReports.map(r => `
          <div style="background:#fff;border:1.5px solid var(--border);border-radius:var(--radius-md);padding:24px;display:flex;align-items:center;gap:20px">
            <div class="avatar-sm" style="width:48px;height:48px;font-size:17px;flex-shrink:0">${getInitials(r.student_name || 'Aluno')}</div>
            <div style="flex:1">
              <div style="font-weight:700;color:var(--navy);font-size:15px">${r.student_name || 'Aluno'} — ${formatPeriod(r.period_start, r.period_end)}</div>
              <div style="font-size:13px;color:var(--muted);margin-top:4px">RM ${r.student_identifier || '--'} · 80 horas estimadas</div>
              <div style="margin-top:12px;padding:12px;background:var(--light-bg);border-radius:8px;font-size:13px;color:var(--muted)">
                <strong>Resumo:</strong> ${r.activities_summary || 'Sem resumo preenchido.'}
              </div>
            </div>
            <div style="display:flex;flex-direction:column;gap:8px;flex-shrink:0">
              <button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'company')" style="background:var(--blue);padding:10px 16px"><i class="bi bi-file-earmark-check-fill me-1"></i> Consultar PDF e Assinar</button>
              <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type} — Apenas Visualização')" style="padding:6px 12px;font-size:12px"><i class="bi bi-eye me-1"></i> Apenas Ver PDF</button>
            </div>
          </div>
        `).join('');
      }
    }

    // Atualiza Estagiários Vinculados com status e botões de ação
    const internsList = document.getElementById('company-interns-list');
    if (internsList) {
      if (internships.length === 0) {
        internsList.innerHTML = '<div class="col-12" style="text-align:center;color:var(--muted);padding:30px">Nenhum estagiário vinculado no momento.</div>';
      } else {
        internsList.innerHTML = internships.map(i => {
          let statusBadge = '<span class="status-badge approved">Ativo</span>';
          let actionsHtml = '';
          if (i.status === 'pending') {
            statusBadge = '<span class="badge bg-warning text-dark"><i class="bi bi-clock me-1"></i> Aguardando Aprovação</span>';
            actionsHtml = `<button class="btn-primary-sm mt-3 w-100" onclick="companyApproveInternship('${i.id}')" style="background:var(--success);font-size:12px;padding:6px 12px"><i class="bi bi-check2 me-1"></i> Aprovar Vínculo</button>`;
          } else if (i.status === 'under_review') {
            statusBadge = '<span class="badge bg-info text-dark"><i class="bi bi-hourglass-split me-1"></i> Aguarda Escola</span>';
          } else if (i.status === 'rejected') {
            statusBadge = '<span class="badge bg-danger">Recusado</span>';
          }
          return `
          <div class="col-md-4">
            <div style="background:#fff;border:1.5px solid var(--border);border-radius:var(--radius-md);padding:24px;text-align:center">
              <div style="width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,var(--sky),var(--blue));display:flex;align-items:center;justify-content:center;font-weight:800;font-size:20px;color:#fff;margin:0 auto 16px">
                ${getInitials(i.student_name || 'Aluno')}
              </div>
              <div style="font-weight:700;font-size:16px;color:var(--navy)">${i.student_name || 'Aluno'}</div>
              <div style="font-size:13px;color:var(--muted);margin-bottom:8px">${i.sector || 'Desenvolvimento'}</div>
              <div style="margin-bottom:12px">${statusBadge}</div>
              <div style="font-size:12px;color:var(--muted)">${formatDate(i.start_date)} a ${formatDate(i.end_date)}</div>
              <div style="margin-top:12px;font-size:13px;color:var(--muted)">${i.total_hours || 400}h estimadas (${i.weekly_hours || 20}h/sem)</div>
              <div style="height:6px;background:var(--light-bg);border-radius:100px;margin-top:8px;overflow:hidden">
                <div style="height:100%;width:75%;background:linear-gradient(90deg,var(--sky),var(--mint));border-radius:100px"></div>
              </div>
              ${actionsHtml}
            </div>
          </div>
        `}).join('');
      }
    }

  } catch (error) {
    console.error('Erro ao carregar dados da empresa:', error);
  }
}

async function companyApproveInternship(internshipId) {
  try {
    toast('⏳ Aprovando proposta de estágio...');
    await api.approveInternship(internshipId);
    toast('✅ Estágio aprovado com sucesso! Proposta enviada para homologação da escola.');
    await loadCompanyData();
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

async function companyRejectInternship(internshipId) {
  const reason = prompt('Informe a justificativa da recusa:') || '';
  if (!reason.trim()) return;
  try {
    toast('⏳ Registrando recusa...');
    await api.rejectInternship(internshipId, reason);
    toast('⚠️ Solicitação de estágio recusada.');
    await loadCompanyData();
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

async function companyApprove(reportId) {
  try {
    toast('⏳ Processando aprovação...');
    await api.approveReport(reportId);
    toast('✅ Relatório aprovado pela empresa! Encaminhado para a escola.');
    await loadCompanyData();
  } catch (error) {
    toast('❌ ' + error.message);
  }
}

async function companyReject(reportId) {
  const notes = prompt('Informe os motivos e observações para a revisão pelo aluno:') || '';
  if (!notes.trim()) return;

  try {
    toast('⏳ Registrando solicitação de revisão...');
    await api.rejectReport(reportId, notes);
    toast('🔄 Relatório devolvido para revisão do aluno.');
    await loadCompanyData();
  } catch (error) {
    toast('❌ ' + error.message);
  }
}

// ─── INTEGRACAO DA ESCOLA (SCHOOL) ───
async function loadSchoolData() {
  try {
    if (!currentUser) {
      const meData = await api.me();
      currentUser = meData.user;
    }

    const initials = getInitials(currentUser.name);
    const userAvatar = document.getElementById('school-user-avatar');
    if (userAvatar) userAvatar.textContent = initials;
    const topAvatar = document.getElementById('school-topbar-avatar');
    if (topAvatar) topAvatar.textContent = initials;
    const userName = document.getElementById('school-user-name');
    if (userName) userName.textContent = currentUser.name;

    // Busca relatórios
    const reportsData = await api.getReports();
    schoolReportsCache = reportsData.reports || [];

    // Busca estágios
    const internshipsData = await api.getInternships();
    const internships = internshipsData.internships || [];
    schoolInternshipsCache = internships;

    // Busca estágios pendentes da escola (sob análise escolar - under_review)
    let pendingInternshipsSchool = [];
    try {
      const pRes = await api.getPendingInternships();
      pendingInternshipsSchool = pRes.internships || [];
    } catch (e) {
      console.warn('Erro ao buscar estágios pendentes da escola:', e);
    }

    const pendingSchool = schoolReportsCache.filter(r => r.status === 'company_approved');
    const signedReports = schoolReportsCache.filter(r => r.status === 'signed' || r.status === 'school_approved');

    // KPIs
    const kpiStudents = document.getElementById('school-kpi-students');
    if (kpiStudents) kpiStudents.textContent = internships.length;
    const kpiPending = document.getElementById('school-kpi-pending');
    if (kpiPending) kpiPending.textContent = pendingSchool.length + pendingInternshipsSchool.length;
    const kpiCompanies = document.getElementById('school-kpi-companies');
    if (kpiCompanies) kpiCompanies.textContent = new Set(internships.map(i => i.company_id)).size || 1;
    const kpiSigned = document.getElementById('school-kpi-signed');
    if (kpiSigned) kpiSigned.textContent = signedReports.length;

    // Badge
    const pendingBadge = document.getElementById('school-pending-badge');
    if (pendingBadge) pendingBadge.textContent = pendingSchool.length + pendingInternshipsSchool.length;

    // Progresso dos Estágios no Overview
    const totalReports = Math.max(schoolReportsCache.length, 1);
    const pctSigned = Math.round((signedReports.length / totalReports) * 100);
    const pctPending = Math.round(((pendingSchool.length + pendingInternshipsSchool.length) / totalReports) * 100);
    const pctActive = Math.max(0, 100 - pctSigned - pctPending);

    const txtCompleted = document.getElementById('school-pct-completed');
    if (txtCompleted) txtCompleted.textContent = `${pctSigned}% (${signedReports.length})`;
    const barCompleted = document.getElementById('school-bar-completed');
    if (barCompleted) barCompleted.style.width = `${pctSigned}%`;

    const txtActive = document.getElementById('school-pct-active');
    if (txtActive) txtActive.textContent = `${pctActive}%`;
    const barActive = document.getElementById('school-bar-active');
    if (barActive) barActive.style.width = `${pctActive}%`;

    const txtPending = document.getElementById('school-pct-pending');
    if (txtPending) txtPending.textContent = `${pctPending}% (${pendingSchool.length + pendingInternshipsSchool.length})`;
    const barPending = document.getElementById('school-bar-pending');
    if (barPending) barPending.style.width = `${pctPending}%`;

    // Lista rápida de pendências (Overview)
    const overviewPending = document.getElementById('school-overview-pending-list');
    if (overviewPending) {
      const allPendingItems = [];

      // Adiciona propostas de estágio pendentes de homologação institucional
      pendingInternshipsSchool.forEach(i => {
        allPendingItems.push(`
          <div class="notif-item" style="border-left:3px solid var(--warning)">
            <div class="avatar-sm" style="flex-shrink:0;background:linear-gradient(135deg,var(--sky),var(--blue))">${getInitials(i.student_name || 'Aluno')}</div>
            <div style="flex:1">
              <div class="notif-text"><strong>${i.student_name || 'Aluno'}</strong> — Termo de Estágio (${i.company_name || 'Empresa'})</div>
              <div class="notif-time">Aprovado pela Empresa · Aguarda Homologação Escolar</div>
            </div>
            <button class="btn-primary-sm" onclick="schoolApproveInternship('${i.id}')" style="background:var(--success);border-color:var(--success);flex-shrink:0;font-size:12px;padding:6px 12px"><i class="bi bi-shield-check me-1"></i> Homologar Estágio</button>
          </div>
        `);
      });

      // Adiciona relatórios pendentes de homologação
      pendingSchool.slice(0, 4).forEach(r => {
        allPendingItems.push(`
          <div class="notif-item">
            <div class="avatar-sm" style="flex-shrink:0">${getInitials(r.student_name || 'Aluno')}</div>
            <div style="flex:1">
              <div class="notif-text"><strong>${r.student_name || 'Aluno'}</strong> — Relatório ${r.report_type}</div>
              <div class="notif-time">Aprovado pela Empresa · Aguarda Escola</div>
            </div>
            <button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'school')" style="background:var(--blue);flex-shrink:0;font-size:12px;padding:6px 12px"><i class="bi bi-file-earmark-check-fill me-1"></i> Consultar e Homologar</button>
          </div>
        `);
      });

      if (allPendingItems.length === 0) {
        overviewPending.innerHTML = '<div style="text-align:center;color:var(--muted);padding:24px">Nenhuma pendência para a escola.</div>';
      } else {
        overviewPending.innerHTML = allPendingItems.join('');
      }
    }

    // Assinatura Digital da Escola
    const sigList = document.getElementById('school-signature-list');
    if (sigList) {
      if (pendingSchool.length === 0) {
        sigList.innerHTML = '<div style="text-align:center;color:var(--muted);padding:24px">Nenhum relatório aguardando homologação no momento.</div>';
      } else {
        sigList.innerHTML = pendingSchool.map(r => `
          <div style="background:var(--light-bg);border-radius:12px;padding:20px;display:flex;align-items:center;gap:16px;border:1px solid var(--border)">
            <div class="notif-icon" style="background:#fff;color:var(--blue);border:1px solid var(--border)"><i class="bi bi-file-earmark-text"></i></div>
            <div style="flex:1">
              <div style="font-weight:700;color:var(--navy)">Relatório ${r.report_type} — ${formatPeriod(r.period_start, r.period_end)}</div>
              <div style="font-size:13px;color:var(--muted)">Aluno: <strong>${r.student_name || 'Aluno'}</strong> (RM ${r.student_identifier || '--'}) · Empresa: <strong>${r.company_name || 'Empresa'}</strong></div>
              <div style="display:flex;gap:12px;margin-top:8px">
                <span style="font-size:12px;color:var(--success)"><i class="bi bi-check-circle-fill"></i> Aluno assinou</span>
                <span style="font-size:12px;color:var(--success)"><i class="bi bi-check-circle-fill"></i> Empresa aprovou</span>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:8px">
              <button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'school')" style="background:var(--navy);padding:8px 16px"><i class="bi bi-shield-check me-1"></i> Consultar PDF e Homologar</button>
              <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="padding:8px 12px" title="Apenas Ver PDF"><i class="bi bi-eye"></i></button>
            </div>
          </div>
        `).join('');
      }
    }

    // Tabela de Auditoria
    filterSchoolReports();

  } catch (error) {
    console.error('Erro ao carregar dados da escola:', error);
  }
}

function exportSchoolInternshipsCSV() {
  if (!schoolInternshipsCache || schoolInternshipsCache.length === 0) {
    toast('⚠️ Nenhum estágio cadastrado para exportação.');
    return;
  }
  const headers = ['Aluno', 'RM / Identificador', 'Empresa', 'Setor', 'Início', 'Término Previsto', 'Carga Semanal (h)', 'Total Estimado (h)', 'Status'];
  const rows = schoolInternshipsCache.map(i => [
    `"${(i.student_name || '').replace(/"/g, '""')}"`,
    `"${(i.student_identifier || '').replace(/"/g, '""')}"`,
    `"${(i.company_name || '').replace(/"/g, '""')}"`,
    `"${(i.sector || '').replace(/"/g, '""')}"`,
    `"${formatDate(i.start_date)}"`,
    `"${formatDate(i.end_date)}"`,
    i.weekly_hours || 0,
    i.total_hours || 0,
    `"${i.status || ''}"`
  ]);

  const csvContent = '\uFEFF' + [headers.join(';'), ...rows.map(r => r.join(';'))].join('\r\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `estagify_relacao_estagios_${new Date().toISOString().split('T')[0]}.csv`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
  toast('📊 Relação de estágios exportada com sucesso (CSV)!');
}

async function schoolApproveInternship(internshipId) {
  try {
    toast('⏳ Homologando estágio e gerando Termo de Compromisso digital...');
    await api.approveInternship(internshipId, 'Homologado pela coordenação', 'school');
    toast('🎉 Estágio ativado! Termo de Compromisso assinado digitalmente com sucesso.');
    await loadSchoolData();
  } catch (err) {
    toast('❌ ' + err.message);
  }
}

function filterSchoolReports() {
  const searchInput = document.getElementById('school-audit-search');
  const statusSelect = document.getElementById('school-audit-status');
  const tbody = document.getElementById('school-audit-tbody');
  if (!tbody) return;

  const query = searchInput ? searchInput.value.toLowerCase().trim() : '';
  const statusFilter = statusSelect ? statusSelect.value : '';

  const filtered = schoolReportsCache.filter(r => {
    const sName = (r.student_name || '').toLowerCase();
    const sId = (r.student_identifier || '').toLowerCase();
    const matchesQuery = !query || sName.includes(query) || sId.includes(query);
    const matchesStatus = !statusFilter || r.status === statusFilter;
    return matchesQuery && matchesStatus;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:24px">Nenhum relatório encontrado para o filtro selecionado.</td></tr>';
    return;
  }

  tbody.innerHTML = filtered.map(r => {
    const isCompanyDone = (r.status === 'company_approved' || r.status === 'signed' || r.status === 'school_approved');
    const isSchoolDone = (r.status === 'signed' || r.status === 'school_approved');

    return `
      <tr>
        <td>
          <strong>${r.student_name || 'Aluno'}</strong>
          <div style="font-size:12px;color:var(--muted)">RM ${r.student_identifier || '--'}</div>
        </td>
        <td>${r.company_name || 'Empresa'}</td>
        <td>${formatPeriod(r.period_start, r.period_end)}</td>
        <td><i class="bi ${isCompanyDone ? 'bi-check-circle-fill' : 'bi-hourglass-split'}" style="color:${isCompanyDone ? 'var(--success)' : 'var(--warning)'}"></i></td>
        <td><i class="bi ${isSchoolDone ? 'bi-check-circle-fill' : 'bi-hourglass-split'}" style="color:${isSchoolDone ? 'var(--success)' : 'var(--warning)'}"></i></td>
        <td>${formatStatusBadge(r.status)}</td>
        <td>
          <div style="display:flex;align-items:center;gap:6px">
            <button class="btn-outline-custom" onclick="previewReport('${r.id}', 'Relatório ${r.report_type}')" style="font-size:11px;padding:4px 8px" title="Consultar PDF"><i class="bi bi-file-earmark-pdf"></i> Ver PDF</button>
            ${isSchoolDone
              ? `<button class="btn-primary-sm" onclick="downloadReport('${r.id}')" style="font-size:11px;padding:4px 8px" title="Baixar PDF"><i class="bi bi-download"></i></button>`
              : r.status === 'company_approved'
                ? `<button class="btn-success-sm" onclick="openReviewAndSignModal('${r.id}', 'school')" style="font-size:11px;padding:4px 8px"><i class="bi bi-shield-check"></i> Homologar</button>`
                : `<span style="font-size:11px;color:var(--muted)">Em fluxo</span>`}
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

async function schoolApprove(reportId) {
  try {
    toast('⏳ Homologando e gerando assinatura digital...');
    await api.approveReport(reportId);
    toast('✅ Relatório homologado e assinado digitalmente com sucesso!');
    await loadSchoolData();
  } catch (error) {
    toast('❌ ' + error.message);
  }
}

async function schoolReject(reportId) {
  const notes = prompt('Informe os motivos para a revisão do relatório:') || '';
  if (!notes.trim()) return;

  try {
    toast('⏳ Registrando solicitação de revisão...');
    await api.rejectReport(reportId, notes);
    toast('🔄 Relatório enviado para revisão.');
    await loadSchoolData();
  } catch (error) {
    toast('❌ ' + error.message);
  }
}

// ─── UTILITARIOS ───
function toast(msg, type = 'auto') {
  const ct = document.getElementById('toastCt');
  if (!ct) return;
  const el = document.createElement('div');
  el.className = 'toast-msg';

  let detectedType = type;
  if (type === 'auto') {
    const lower = String(msg).toLowerCase();
    if (msg.includes('✅') || lower.includes('sucesso') || lower.includes('aprovado') || lower.includes('homologado')) {
      detectedType = 'success';
    } else if (msg.includes('❌') || lower.includes('erro') || lower.includes('falha') || lower.includes('inválid')) {
      detectedType = 'error';
    } else if (msg.includes('⚠️') || lower.includes('atenção') || lower.includes('pendênc') || lower.includes('revisão')) {
      detectedType = 'warning';
    } else {
      detectedType = 'info';
    }
  }

  el.classList.add('toast-' + detectedType);
  el.innerHTML = `<span>${msg}</span><i class="bi bi-x-lg ms-auto" style="font-size:11px;opacity:.6"></i>`;
  el.onclick = () => el.remove();
  ct.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(10px)';
    el.style.transition = 'all .3s cubic-bezier(.4,0,.2,1)';
    setTimeout(() => el.remove(), 300);
  }, 4000);
}

function scrollToFeatures() {
  const el = document.getElementById('features');
  if (el) el.scrollIntoView({ behavior: 'smooth' });
}

function scrollToTop() {
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function initScrollToTop() {
  const btn = document.getElementById('btn-back-to-top');
  if (!btn) return;
  window.addEventListener('scroll', () => {
    if (window.scrollY > 300) {
      btn.classList.add('visible');
    } else {
      btn.classList.remove('visible');
    }
  });
}

function toggleMobileNav() {
  const menu = document.getElementById('mobile-nav-menu');
  const icon = document.getElementById('mobile-menu-icon');
  if (!menu) return;
  const isHidden = menu.style.display === 'none' || !menu.style.display;
  menu.style.display = isHidden ? 'block' : 'none';
  if (icon) {
    if (isHidden) {
      icon.classList.remove('bi-list');
      icon.classList.add('bi-x-lg');
    } else {
      icon.classList.remove('bi-x-lg');
      icon.classList.add('bi-list');
    }
  }
}

function handleQuickValidate(e) {
  if (e) e.preventDefault();
  const input = document.getElementById('quick-val-code');
  if (!input) return;
  const code = input.value.trim().toUpperCase();
  if (!code) {
    toast('⚠️ Digite o código verificador do documento.', 'warning');
    return;
  }
  window.open(`/validar/${encodeURIComponent(code)}`, '_blank');
}

// ─── MÁSCARAS DE FORMULÁRIO (CPF, CNPJ, TELEFONE) ───
function formatMaskValue(val, maskType) {
  if (!val) return '';
  const str = String(val).trim();
  const digits = str.replace(/\D/g, '');
  if (!digits) return str;

  if (maskType === 'cpf') {
    const d = digits.slice(0, 11);
    if (d.length <= 3) return d;
    if (d.length <= 6) return d.replace(/(\d{3})(\d+)/, '$1.$2');
    if (d.length <= 9) return d.replace(/(\d{3})(\d{3})(\d+)/, '$1.$2.$3');
    return d.replace(/(\d{3})(\d{3})(\d{3})(\d{1,2})/, '$1.$2.$3-$4');
  }

  if (maskType === 'cnpj') {
    const d = digits.slice(0, 14);
    if (d.length <= 2) return d;
    if (d.length <= 5) return d.replace(/(\d{2})(\d+)/, '$1.$2');
    if (d.length <= 8) return d.replace(/(\d{2})(\d{3})(\d+)/, '$1.$2.$3');
    if (d.length <= 12) return d.replace(/(\d{2})(\d{3})(\d{3})(\d+)/, '$1.$2.$3/$4');
    return d.replace(/(\d{2})(\d{3})(\d{3})(\d{4})(\d{1,2})/, '$1.$2.$3/$4-$5');
  }

  if (maskType === 'cpf-cnpj') {
    if (digits.length <= 11) {
      const d = digits;
      if (d.length <= 3) return d;
      if (d.length <= 6) return d.replace(/(\d{3})(\d+)/, '$1.$2');
      if (d.length <= 9) return d.replace(/(\d{3})(\d{3})(\d+)/, '$1.$2.$3');
      return d.replace(/(\d{3})(\d{3})(\d{3})(\d{1,2})/, '$1.$2.$3-$4');
    } else {
      const d = digits.slice(0, 14);
      return d.replace(/(\d{2})(\d{3})(\d{3})(\d{4})(\d{1,2})/, '$1.$2.$3/$4-$5');
    }
  }

  if (maskType === 'phone') {
    const d = digits.slice(0, 11);
    if (d.length <= 2) return d.length ? `(${d}` : '';
    if (d.length <= 6) return d.replace(/(\d{2})(\d+)/, '($1) $2');
    if (d.length <= 10) return d.replace(/(\d{2})(\d{4})(\d+)/, '($1) $2-$3');
    return d.replace(/(\d{2})(\d{5})(\d{4})/, '($1) $2-$3');
  }

  return val;
}

function applyMaskToInput(input) {
  if (!input) return;
  const maskType = input.getAttribute('data-mask');
  if (!maskType) return;
  const raw = input.value;
  const digits = raw.replace(/\D/g, '');
  if (maskType === 'cpf-cnpj' && digits.length > 0 && digits.length <= 8 && !raw.includes('.') && !raw.includes('-')) {
    return;
  }
  input.value = formatMaskValue(raw, maskType);
}

function onRegisterRoleChange() {
  const role = document.getElementById('reg-role')?.value;
  const nameLabel = document.getElementById('reg-name-label');
  const nameInput = document.getElementById('reg-name');
  const idLabel = document.getElementById('reg-identifier-label');
  const idInput = document.getElementById('reg-identifier');

  if (!idInput) return;

  if (role === 'student') {
    if (nameLabel) nameLabel.textContent = 'Nome Completo do Aluno(a)';
    if (nameInput) nameInput.placeholder = 'Ex: Ana Clara Souza';
    if (idLabel) idLabel.textContent = 'RM (Registro de Matrícula)';
    idInput.placeholder = 'Ex: 123456 ou CPF';
    idInput.setAttribute('data-mask', 'cpf-cnpj');
    idInput.maxLength = 18;
  } else if (role === 'company') {
    if (nameLabel) nameLabel.textContent = 'Razão Social / Nome da Empresa';
    if (nameInput) nameInput.placeholder = 'Ex: TechCorp Inovação Digital Ltda.';
    if (idLabel) idLabel.textContent = 'CNPJ da Empresa';
    idInput.placeholder = '00.000.000/0000-00';
    idInput.setAttribute('data-mask', 'cnpj');
    idInput.maxLength = 18;
  } else if (role === 'school') {
    if (nameLabel) nameLabel.textContent = 'Nome da Instituição de Ensino';
    if (nameInput) nameInput.placeholder = 'Ex: ETEC Vasco Antônio Venchiarutti';
    if (idLabel) idLabel.textContent = 'CNPJ ou Código MEC';
    idInput.placeholder = '00.000.000/0000-00';
    idInput.setAttribute('data-mask', 'cnpj');
    idInput.maxLength = 18;
  }
  applyMaskToInput(idInput);
}

function initInputMasks() {
  document.addEventListener('input', (e) => {
    const target = e.target;
    if (target && target.matches && target.matches('input[data-mask]')) {
      const maskType = target.getAttribute('data-mask');
      if (maskType) {
        const raw = target.value;
        const digits = raw.replace(/\D/g, '');
        if (maskType === 'cpf-cnpj' && digits.length > 0 && digits.length <= 8 && !raw.includes('.') && !raw.includes('-')) {
          return;
        }
        target.value = formatMaskValue(raw, maskType);
      }
    }
  });

  document.querySelectorAll('input[data-mask]').forEach(inp => {
    if (inp.value) {
      applyMaskToInput(inp);
    }
  });

  onRegisterRoleChange();
}

// ─── INICIALIZACAO ───
document.addEventListener('DOMContentLoaded', async () => {
  initInputMasks();
  initScrollToTop();

  // Fechamento de modal com clique fora e ESC
  const pdfModal = document.getElementById('pdf-viewer-modal');
  if (pdfModal) {
    pdfModal.addEventListener('click', (e) => {
      if (e.target === pdfModal) {
        closePdfViewer();
      }
    });
  }
  const internModal = document.getElementById('modal-new-internship');
  if (internModal) {
    internModal.addEventListener('click', (e) => {
      if (e.target === internModal) {
        closeNewInternshipModal();
      }
    });
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      const modal = document.getElementById('pdf-viewer-modal');
      if (modal && modal.style.display !== 'none') {
        closePdfViewer();
      }
      const iModal = document.getElementById('modal-new-internship');
      if (iModal && iModal.style.display !== 'none') {
        closeNewInternshipModal();
      }
    }
  });

  if (api.token) {
    try {
      const data = await api.me();
      currentUser = data.user;
      loginAs(currentUser.role);
    } catch (e) {
      api.setToken(null);
      showPage('page-landing');
    }
  }

  // Auto-abrir login quando redirecionado pelo admin (?show=login)
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('show') === 'login' && !api.token) {
    openLogin();
    // Limpa o parâmetro da URL sem recarregar
    window.history.replaceState({}, document.title, '/');
  }
});
