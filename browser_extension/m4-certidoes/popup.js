const status = document.getElementById('status');
const details = document.getElementById('details');
const button = document.getElementById('fill');
let cliente;
const mostrarCliente = ({m4ClienteSelecionado, m4ClienteSelecionadoEm}) => {
  if (!m4ClienteSelecionado || !m4ClienteSelecionadoEm || Date.now() - m4ClienteSelecionadoEm > 30 * 60 * 1000) {
    status.textContent = 'Nenhum cliente selecionado. Abra o cadastro no M4 primeiro.';
    status.className = 'warn';
    return;
  }
  cliente = m4ClienteSelecionado;
  status.textContent = abaSinarm ? 'Cliente pronto. Portal SINARM reconhecido:' : 'Cliente pronto para preenchimento:';
  status.className = 'ok';
  details.innerHTML = `<strong>${cliente.nome || 'Sem nome'}</strong><br><span class="muted">CPF: ${cliente.cpf || 'não informado'}</span>`;
  button.disabled = false;
};
const carregarCliente = async () => {
  let salvo = await chrome.storage.local.get(['m4ClienteSelecionado', 'm4ClienteSelecionadoEm']);
  if (!salvo.m4ClienteSelecionado) {
    const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
    if (tab?.id) {
      try {
        const [resultado] = await chrome.scripting.executeScript({target: {tabId: tab.id}, func: () => {
          const node = document.querySelector('[data-m4-client-payload]');
          if (!node) return null;
          try { return JSON.parse(node.textContent || node.dataset.m4ClientPayload || '{}'); } catch (_) { return null; }
        }});
        if (resultado?.result?.id) {
          await chrome.storage.local.set({m4ClienteSelecionado: resultado.result, m4ClienteSelecionadoEm: Date.now()});
          salvo = await chrome.storage.local.get(['m4ClienteSelecionado', 'm4ClienteSelecionadoEm']);
        }
      } catch (_) {}
    }
  }
  mostrarCliente(salvo);
};
carregarCliente();

const pcpiBox = document.getElementById('pcpi');
const tipoSelect = document.getElementById('tipoCertidao');
const anexoInfo = document.getElementById('anexo');
let abaPcpi = false;
let abaSinarm = false;
(async () => {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  try {
    const url = new URL(tab?.url || '');
    abaPcpi = url.hostname === 'portal.pi.gov.br';
    abaSinarm = url.hostname === 'servicos.pf.gov.br'
      && (url.pathname.startsWith('/sinarm-internet/faces/publico/incluirReqAquisicaoArmaFogo/')
        || url.pathname.startsWith('/sinarm-internet/faces/publico/incluirReqRegistroArmaFogo/'));
  } catch (_) {}
  if (abaSinarm) {
    button.textContent = 'Preencher dados disponíveis no M4';
    status.textContent = 'Portal SINARM reconhecido. Revise os dados antes de continuar.';
    status.className = 'muted';
  }
  if (!abaPcpi) return;
  pcpiBox.hidden = false;
  const {m4PcpiTipoCertidao} = await chrome.storage.local.get('m4PcpiTipoCertidao');
  if (m4PcpiTipoCertidao) tipoSelect.value = m4PcpiTipoCertidao;
  tipoSelect.addEventListener('change', () => chrome.storage.local.set({m4PcpiTipoCertidao: tipoSelect.value}));
  setTimeout(() => {
    anexoInfo.textContent = cliente?.documento_identificacao_url
      ? 'O documento de identificação (RG/CNH) do cadastro será anexado.'
      : 'Nenhum RG/CNH com arquivo no cadastro: anexe manualmente.';
  }, 300);
})();

const bytesToBase64 = (buffer) => {
  const bytes = new Uint8Array(buffer);
  let binary = '';
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(binary);
};

const baixarDocumento = async () => {
  if (!cliente?.documento_identificacao_url) return null;
  const resp = await fetch(cliente.documento_identificacao_url, {credentials: 'include', cache: 'no-store'});
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
  const type = (resp.headers.get('Content-Type') || 'application/octet-stream').split(';')[0];
  if (type.startsWith('text/html')) throw new Error('sessão do M4 expirada');
  return {name: resp.headers.get('X-M4-Filename') || 'documento', type, base64: bytesToBase64(await resp.arrayBuffer())};
};

button.addEventListener('click', async () => {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  if (!tab?.id) return;
  if (abaSinarm) {
    let response = {ok: false, filled: 0};
    try {
      response = await chrome.tabs.sendMessage(tab.id, {type: 'M4_SINARM_FILL_NOW'});
    } catch (_) {
      status.textContent = 'Não foi possível acessar a página. Recarregue o portal e tente novamente.';
      status.className = 'warn';
      return;
    }
    status.textContent = response?.ok
      ? `Preenchidos ${response.filled} campo(s) disponíveis no cadastro M4. Revise tudo; CAPTCHA, aceites/termos e envio continuam manuais.`
      : 'Nenhum campo M4 em branco compatível foi encontrado nesta tela.';
    status.className = response?.ok ? 'ok' : 'warn';
    return;
  }
  const extras = {};
  let avisoAnexo = '';
  if (abaPcpi) {
    extras.tipoCertidao = tipoSelect.value;
    try {
      extras.arquivo = await baixarDocumento();
    } catch (error) {
      avisoAnexo = ` Não foi possível baixar o documento (${error.message}); anexe manualmente.`;
    }
  }
  let response = {ok: false, filled: 0};
  try {
    // Injeta somente no frame principal. O próprio script relaya o comando
    // para os iframes, evitando o iframe externo do reCAPTCHA.
    await chrome.scripting.executeScript({target: {tabId: tab.id}, files: ['portal-fill.js']});
    response = await chrome.tabs.sendMessage(tab.id, {type: 'M4_FILL_NOW', extras}).catch(() => response);
  } catch (error) {
    try {
      await chrome.scripting.executeScript({target: {tabId: tab.id}, files: ['portal-fill.js']});
      response = await chrome.tabs.sendMessage(tab.id, {type: 'M4_FILL_NOW', extras}).catch(() => response);
    } catch (_) {
      status.textContent = 'Não foi possível acessar esta página. Recarregue o portal e tente novamente.';
      status.className = 'warn';
      return;
    }
  }
  status.textContent = (response?.ok
    ? `Preenchidos e conferidos: ${response.filled} campo(s). Revise o formulário antes de continuar.`
    : 'Nenhum campo visível compatível foi encontrado. Verifique se o formulário terminou de carregar.') + avisoAnexo;
  status.className = response?.ok && !avisoAnexo ? 'ok' : 'warn';
});
