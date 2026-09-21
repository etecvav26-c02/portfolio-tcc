// main.js - Lógica e integração da interface Estagify

let currentUser = null;
let currentInternship = null;
let schoolReportsCache = [];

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

function toggleAuthTab(tab) {
  const loginForm = document.getElementById('form-login');
  const regForm = document.getElementById('form-register');
  const tabLogin = document.getElementById('tab-login');
  const tabReg = document.getElementById('tab-register');
  if (tab === 'login') {
    if (loginForm) loginForm.style.display = 'block';
    if (regForm) regForm.style.display = 'none';
    if (tabLogin) tabLogin.classList.add('active');
    if (tabReg) tabReg.classList.remove('active');
  } else {
    if (loginForm) loginForm.style.display = 'none';
    if (regForm) regForm.style.display = 'block';
    if (tabLogin) tabLogin.classList.remove('active');
    if (tabReg) tabReg.classList.add('active');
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
    currentInternship = internships[0] || null;

    if (currentInternship) {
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

      // Preenche form novo relatório
      const repInternId = document.getElementById('rep-internship-id');
      if (repInternId) repInternId.value = currentInternship.id;
      const repCompName = document.getElementById('rep-company-name');
      if (repCompName) repCompName.value = compName;
      const repSupName = document.getElementById('rep-supervisor-name');
      if (repSupName) repSupName.value = supName;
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
    if (cpfInput && !cpfInput.value) cpfInput.value = sCpf;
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
    if (cpfInput) cpfInput.value = (currentInternship && currentInternship.supervisor_cpf) || '';
    if (roleInput) roleInput.value = (currentInternship && currentInternship.supervisor_role) || 'Supervisor(a) de Estágio';

    if (confirmText) confirmText.textContent = 'Declaro sob as penas da lei que revisei o relatório em PDF acima e atesto a veracidade das atividades e cumprimento da carga horária informada.';
    if (btnSign) btnSign.innerHTML = '<i class="bi bi-pen-fill me-1"></i> Assinar e Aprovar Relatório';
  } else if (role === 'school') {
    if (titleEl) titleEl.textContent = 'Consulta e Homologação Digital (Escola / Coordenação)';
    if (nameLabel) nameLabel.textContent = 'Nome do Responsável Escolar';
    if (cpfLabel) cpfLabel.textContent = 'CPF / Matrícula do Responsável';
    if (roleLabel) roleLabel.textContent = 'Função na Instituição de Ensino';

    if (nameInput) nameInput.value = (currentUser ? currentUser.name : 'Coordenador(a) de Estágios');
    if (cpfInput) cpfInput.value = (currentUser && currentUser.identifier) || '';
    if (roleInput) roleInput.value = 'Coordenador(a) de Estágios';

    if (confirmText) confirmText.textContent = 'Homologo este relatório de estágio e autorizo a emissão de certificação digital PAdES / ICP-Brasil no documento oficial.';
    if (btnSign) btnSign.innerHTML = '<i class="bi bi-shield-check me-1"></i> Homologar e Emitir Certificação';
  } else if (role === 'student') {
    if (titleEl) titleEl.textContent = 'Consulta e Assinatura Digital do Aluno(a)';
    if (nameLabel) nameLabel.textContent = 'Nome Completo do Aluno(a)';
    if (cpfLabel) cpfLabel.textContent = 'CPF / Documento do Aluno(a)';
    if (roleLabel) roleLabel.textContent = 'Curso / Habilitação Profissional';

    if (nameInput) nameInput.value = (currentUser ? currentUser.name : '');
    if (cpfInput) cpfInput.value = (currentUser && currentUser.identifier) || '';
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
  currentReviewReportId = null;
  currentReviewRole = null;

  if (iframe && iframe.src) {
    try {
      URL.revokeObjectURL(iframe.src);
    } catch (e) {}
    iframe.src = 'about:blank';
  }
  if (footerEl) footerEl.style.display = 'none';
  if (modal) modal.style.display = 'none';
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

    const pendingReports = reports.filter(r => r.status === 'sent');
    const approvedReports = reports.filter(r => r.status === 'company_approved' || r.status === 'signed' || r.status === 'school_approved');
    const signedReports = reports.filter(r => r.status === 'signed' || r.status === 'school_approved');

    // Atualiza KPIs
    const kpiInterns = document.getElementById('company-kpi-interns');
    if (kpiInterns) kpiInterns.textContent = internships.length;
    const kpiPending = document.getElementById('company-kpi-pending');
    if (kpiPending) kpiPending.textContent = pendingReports.length;
    const kpiApproved = document.getElementById('company-kpi-approved');
    if (kpiApproved) kpiApproved.textContent = approvedReports.length;
    const kpiSigs = document.getElementById('company-kpi-signatures');
    if (kpiSigs) kpiSigs.textContent = signedReports.length;

    // Atualiza Badge
    const pendingBadge = document.getElementById('company-pending-badge');
    if (pendingBadge) pendingBadge.textContent = pendingReports.length;

    // Atualiza tabela recente de aprovação (Overview)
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

    // Atualiza Fila de Aprovação (Cards)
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

    // Atualiza Estagiários Vinculados
    const internsList = document.getElementById('company-interns-list');
    if (internsList) {
      if (internships.length === 0) {
        internsList.innerHTML = '<div class="col-12" style="text-align:center;color:var(--muted);padding:30px">Nenhum estagiário vinculado no momento.</div>';
      } else {
        internsList.innerHTML = internships.map(i => `
          <div class="col-md-4">
            <div style="background:#fff;border:1.5px solid var(--border);border-radius:var(--radius-md);padding:24px;text-align:center">
              <div style="width:56px;height:56px;border-radius:50%;background:linear-gradient(135deg,var(--sky),var(--blue));display:flex;align-items:center;justify-content:center;font-weight:800;font-size:20px;color:#fff;margin:0 auto 16px">
                ${getInitials(i.student_name || 'Aluno')}
              </div>
              <div style="font-weight:700;font-size:16px;color:var(--navy)">${i.student_name || 'Aluno'}</div>
              <div style="font-size:13px;color:var(--muted);margin-bottom:12px">${i.sector || 'Desenvolvimento'}</div>
              <span class="status-badge approved">Ativo</span>
              <div style="margin-top:16px;font-size:13px;color:var(--muted)">${i.total_hours || 400}h estimadas</div>
              <div style="height:6px;background:var(--light-bg);border-radius:100px;margin-top:8px;overflow:hidden">
                <div style="height:100%;width:75%;background:linear-gradient(90deg,var(--sky),var(--mint));border-radius:100px"></div>
              </div>
            </div>
          </div>
        `).join('');
      }
    }

  } catch (error) {
    console.error('Erro ao carregar dados da empresa:', error);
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

    const pendingSchool = schoolReportsCache.filter(r => r.status === 'company_approved');
    const signedReports = schoolReportsCache.filter(r => r.status === 'signed' || r.status === 'school_approved');

    // KPIs
    const kpiStudents = document.getElementById('school-kpi-students');
    if (kpiStudents) kpiStudents.textContent = internships.length;
    const kpiPending = document.getElementById('school-kpi-pending');
    if (kpiPending) kpiPending.textContent = pendingSchool.length;
    const kpiCompanies = document.getElementById('school-kpi-companies');
    if (kpiCompanies) kpiCompanies.textContent = new Set(internships.map(i => i.company_id)).size || 1;
    const kpiSigned = document.getElementById('school-kpi-signed');
    if (kpiSigned) kpiSigned.textContent = signedReports.length;

    // Badge
    const pendingBadge = document.getElementById('school-pending-badge');
    if (pendingBadge) pendingBadge.textContent = pendingSchool.length;

    // Progresso dos Estágios no Overview
    const totalReports = Math.max(schoolReportsCache.length, 1);
    const pctSigned = Math.round((signedReports.length / totalReports) * 100);
    const pctPending = Math.round((pendingSchool.length / totalReports) * 100);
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
    if (txtPending) txtPending.textContent = `${pctPending}% (${pendingSchool.length})`;
    const barPending = document.getElementById('school-bar-pending');
    if (barPending) barPending.style.width = `${pctPending}%`;

    // Lista rápida de pendências (Overview)
    const overviewPending = document.getElementById('school-overview-pending-list');
    if (overviewPending) {
      if (pendingSchool.length === 0) {
        overviewPending.innerHTML = '<div style="text-align:center;color:var(--muted);padding:24px">Nenhuma pendência para a escola.</div>';
      } else {
        overviewPending.innerHTML = pendingSchool.slice(0, 4).map(r => `
          <div class="notif-item">
            <div class="avatar-sm" style="flex-shrink:0">${getInitials(r.student_name || 'Aluno')}</div>
            <div style="flex:1">
              <div class="notif-text"><strong>${r.student_name || 'Aluno'}</strong> — Relatório ${r.report_type}</div>
              <div class="notif-time">Aprovado pela Empresa · Aguarda Escola</div>
            </div>
            <button class="btn-primary-sm" onclick="openReviewAndSignModal('${r.id}', 'school')" style="background:var(--blue);flex-shrink:0;font-size:12px;padding:6px 12px"><i class="bi bi-file-earmark-check-fill me-1"></i> Consultar e Homologar</button>
          </div>
        `).join('');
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
function toast(msg) {
  const ct = document.getElementById('toastCt');
  if (!ct) return;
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
  const el = document.getElementById('features');
  if (el) el.scrollIntoView({ behavior: 'smooth' });
}

// ─── INICIALIZACAO ───
document.addEventListener('DOMContentLoaded', async () => {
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
});
