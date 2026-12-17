(() => {
  const ACQUISITION_PATH = '/sinarm-internet/faces/publico/incluirReqAquisicaoArmaFogo/';
  const REGISTRATION_PATH = '/sinarm-internet/faces/publico/incluirReqRegistroArmaFogo/';
  const DIGITS = (value) => String(value || '').replace(/\D/g, '');
  const norm = (value) => String(value || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim().toLowerCase();

  const visibleEditable = (field) => Boolean(field)
    && !field.disabled
    && !field.readOnly
    && field.type !== 'hidden'
    && field.type !== 'password'
    && field.type !== 'checkbox'
    && field.type !== 'radio'
    && field.type !== 'submit'
    && field.type !== 'button'
    && field.type !== 'image'
    && field.getAttribute?.('aria-hidden') !== 'true'
    && (!field.getClientRects || field.getClientRects().length > 0);

  const getById = (id) => document.getElementById(id);
  const getByName = (name) => document.getElementsByName(name)?.[0] || null;

  const fireChanges = (field) => {
    field.dispatchEvent(new Event('input', {bubbles: true}));
    field.dispatchEvent(new Event('change', {bubbles: true}));
  };

  const setBlankValue = (field, value) => {
    if (!visibleEditable(field) || value === undefined || value === null) return false;
    const text = String(value).trim();
    if (!text || String(field.value || '').trim()) return false;
    const tag = field.tagName?.toUpperCase();
    const proto = tag === 'SELECT' ? HTMLSelectElement.prototype
      : tag === 'TEXTAREA' ? HTMLTextAreaElement.prototype
        : HTMLInputElement.prototype;
    const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
    try {
      if (tag === 'SELECT') {
        const wanted = norm(text);
        const option = [...field.options].find((item) => norm(item.value) === wanted || norm(item.textContent) === wanted);
        if (!option) return false;
        if (setter) setter.call(field, option.value);
        else field.value = option.value;
      } else if (setter) {
        setter.call(field, text);
      } else {
        field.value = text;
      }
    } catch (_) {
      return false;
    }
    fireChanges(field);
    return String(field.value || '').trim() !== '';
  };

  const formatDocument = (digits) => digits.length === 11
    ? digits.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, '$1.$2.$3-$4')
    : digits.length === 14
      ? digits.replace(/(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})/, '$1.$2.$3/$4-$5')
      : '';

  const formatDate = (value) => {
    const text = String(value || '').trim();
    let match = text.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (match) return `${match[3]}/${match[2]}/${match[1]}`;
    match = text.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
    return match ? text : '';
  };

  const choosePersonType = (data, mode) => {
    const doc = DIGITS(data.cpf || data.documento);
    const type = doc.length === 11 ? 'pf' : doc.length === 14 ? 'pj' : '';
    if (!type) return {type: '', digits: ''};
    const ids = mode === 'acquisition'
      ? ['formGeral:formTabIdentificacao:tipoPessoa:0', 'formGeral:formTabIdentificacao:tipoPessoa:1']
      : ['form-consulta-requerimento-registro:tipoPessoa:0', 'form-consulta-requerimento-registro:tipoPessoa:1'];
    const radios = ids.map(getById);
    const target = radios[type === 'pf' ? 0 : 1];
    let filled = 0;
    if (target && !target.checked && !target.disabled) {
      target.checked = true;
      fireChanges(target);
      filled++;
    }
    return {type, digits: doc, filled};
  };

  const setPhone = (dddId, phoneId, values) => {
    const raw = values.map(DIGITS).find((value) => value.length >= 10 && value.length <= 11) || '';
    if (!raw) return 0;
    let filled = 0;
    if (setBlankValue(getById(dddId), raw.slice(0, 2))) filled++;
    if (setBlankValue(getById(phoneId), raw.slice(2))) filled++;
    return filled;
  };

  const fillAcquisition = (data) => {
    const documentInfo = choosePersonType(data, 'acquisition');
    let filled = documentInfo.filled || 0;
    const doc = formatDocument(documentInfo.digits);
    const map = [
      ['formGeral:formTabIdentificacao:numeroCPF', documentInfo.type === 'pf' ? doc : ''],
      ['formGeral:formTabIdentificacao:nomePF', data.nome || data.nome_completo],
      ['formGeral:formTabIdentificacao:nomePaiPf', data.nome_pai],
      ['formGeral:formTabIdentificacao:nomeMae', data.nome_mae],
      ['formGeral:formTabIdentificacao:dataNascInputDate', formatDate(data.data_nascimento)],
      ['formGeral:formTabIdentificacao:numRG', data.rg],
      ['formGeral:formTabIdentificacao:orgaoExpRG', data.rg_emissor],
      ['formGeral:formTabIdentificacao:dtExpRGInputDate', formatDate(data.rg_data_emissao)],
      ['formGeral:formTabIdentificacao:estadoCivil', data.estado_civil],
      ['formGeral:formTabIdentificacao:prof', data.profissao],
      ['formGeral:formTabIdentificacao:email', data.email],
      ['formGeral:formTabIdentificacao:cepRes', data.cep],
      ['formGeral:formTabIdentificacao:logradouroRes', data.logradouro || data.endereco],
      ['formGeral:formTabIdentificacao:numRes', data.numero],
      ['formGeral:formTabIdentificacao:complRes', data.complemento],
      ['formGeral:formTabIdentificacao:bairroRes', data.bairro]
    ];
    map.forEach(([id, value]) => { if (setBlankValue(getById(id), value)) filled++; });
    filled += setPhone('formGeral:formTabIdentificacao:dddTelCelRes', 'formGeral:formTabIdentificacao:telCelRes', [data.celular, data.telefone]);

    const cidade = data.cidade || '';
    const uf = data.uf || data.estado || '';
    if (cidade && setBlankValue(getById('formGeral:formTabIdentificacao:municipioRes'), cidade)) filled++;
    if (uf && setBlankValue(getById('formGeral:formTabIdentificacao:ufRes'), uf)) filled++;

    return filled;
  };

  const fillRegistrationStart = (data) => {
    const documentInfo = choosePersonType(data, 'registration');
    let filled = documentInfo.filled || 0;
    if (setBlankValue(getByName('form-consulta-requerimento-registro:j_id57'), formatDocument(documentInfo.digits))) filled++;
    return filled;
  };

  const fill = (data) => {
    if (location.hostname !== 'servicos.pf.gov.br') return 0;
    if (location.pathname.startsWith(ACQUISITION_PATH)) return fillAcquisition(data);
    if (location.pathname.startsWith(REGISTRATION_PATH)) return fillRegistrationStart(data);
    return 0;
  };

  chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message?.type !== 'M4_SINARM_FILL_NOW') return false;
    chrome.storage.local.get(['m4ClienteSelecionado', 'm4ClienteSelecionadoEm']).then(({m4ClienteSelecionado: data, m4ClienteSelecionadoEm: savedAt}) => {
      if (!data || !savedAt || Date.now() - savedAt > 30 * 60 * 1000) {
        return chrome.storage.local.remove(['m4ClienteSelecionado', 'm4ClienteSelecionadoEm']).then(() => 0);
      }
      return fill(data);
    }).then((filled) => {
      sendResponse({ok: filled > 0, filled});
    }).catch(() => sendResponse({ok: false, filled: 0}));
    return true;
  });
})();
