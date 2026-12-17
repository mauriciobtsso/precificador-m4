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
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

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

  // Usa foco e blur nativos para acionar os handlers do JSF como ao sair do campo.
  // Não sintetiza Tab: eventos de teclado sintéticos não realizam a navegação nativa.
  const setAndBlurBlank = (field, value) => {
    if (!visibleEditable(field) || !String(value || '').trim() || String(field.value || '').trim()) return false;
    try { field.focus?.(); } catch (_) {}
    const changed = setBlankValue(field, value);
    if (changed) {
      try { field.blur?.(); } catch (_) {}
    }
    return changed;
  };

  const setSelectOption = (field, option) => {
    if (!visibleEditable(field) || !option) return false;
    const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value')?.set;
    try {
      if (setter) setter.call(field, option.value);
      else field.value = option.value;
    } catch (_) { return false; }
    fireChanges(field);
    return String(field.value || '') === String(option.value || '');
  };

  const setSex = (field, value) => {
    const sex = norm(value);
    if (!field || String(field.value || '').trim()) return false;
    const target = sex === 'm' || sex === 'masculino' ? 'masculino'
      : sex === 'f' || sex === 'feminino' ? 'feminino' : '';
    if (!target) return false;
    const options = [...(field.options || [])].filter((option) => {
      const val = norm(option.value);
      const label = norm(option.textContent);
      return val === target || label === target || (target === 'masculino' && val === 'm') || (target === 'feminino' && val === 'f');
    });
    return options.length === 1 && setSelectOption(field, options[0]);
  };

  const chooseResidential = (field) => {
    const options = [...(field?.options || [])].filter((option) => norm(option.textContent) === 'residencial');
    return options.length === 1 && setSelectOption(field, options[0]);
  };

  const checkFromData = (field, checked) => {
    if (!field || field.disabled || !checked || field.checked
      || field.getAttribute?.('aria-hidden') === 'true'
      || (field.getClientRects && field.getClientRects().length === 0)) return false;
    field.checked = true;
    fireChanges(field);
    return true;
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

  const fillAcquisition = async (data) => {
    const documentInfo = choosePersonType(data, 'acquisition');
    let filled = documentInfo.filled || 0;
    const doc = formatDocument(documentInfo.digits);
    const cpfField = getById('formGeral:formTabIdentificacao:numeroCPF');
    if (documentInfo.type === 'pf' && setAndBlurBlank(cpfField, doc)) {
      filled++;
      await wait(250);
    }
    const sexField = getById('formGeral:formTabIdentificacao:sex');
    if (setSex(sexField, data.sexo)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:categoriasPF'), data.categoria_sinarm)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:paisNasc'), data.pais_nascimento)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:ufNasc'), data.uf_nascimento)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:municNasc'), data.municipio_nascimento)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:ufExpeRG'), data.uf_rg_emissao)) filled++;
    if (setBlankValue(getById('formGeral:formTabIdentificacao:tituloEle'), data.titulo_eleitoral)) filled++;
    if (checkFromData(getById('formGeral:formTabIdentificacao:checkAposentado'), data.aposentado)) filled++;
    if (checkFromData(getById('formGeral:formTabIdentificacao:checkProcurador'), data.procurador_ativo)) filled++;

    const map = [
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
    ];
    map.forEach(([id, value]) => { if (setBlankValue(getById(id), value)) filled++; });

    const cep = DIGITS(data.cep);
    const cepField = getById('formGeral:formTabIdentificacao:cepRes');
    if (cep.length === 8 && setAndBlurBlank(cepField, cep)) {
      filled++;
      await wait(250);
    }
    if (chooseResidential(getById('formGeral:formTabIdentificacao:tipoEndResidencial'))) filled++;

    const addressMap = [
      ['formGeral:formTabIdentificacao:logradouroRes', data.logradouro || data.endereco],
      ['formGeral:formTabIdentificacao:numRes', data.numero],
      ['formGeral:formTabIdentificacao:complRes', data.complemento],
      ['formGeral:formTabIdentificacao:bairroRes', data.bairro]
    ];
    addressMap.forEach(([id, value]) => { if (setBlankValue(getById(id), value)) filled++; });
    filled += setPhone('formGeral:formTabIdentificacao:dddTelFixoComerRes', 'formGeral:formTabIdentificacao:telFixoComerRes', [data.telefone_fixo]);
    filled += setPhone('formGeral:formTabIdentificacao:dddTelCelRes', 'formGeral:formTabIdentificacao:telCelRes', [data.celular]);

    const cidade = data.cidade || '';
    const uf = data.uf || data.estado || '';
    if (uf && setBlankValue(getById('formGeral:formTabIdentificacao:ufRes'), uf)) {
      filled++;
      await wait(250);
    }
    if (cidade && setBlankValue(getById('formGeral:formTabIdentificacao:municipioRes'), cidade)) filled++;

    const profissionalCep = DIGITS(data.cep_prof);
    if (profissionalCep.length === 8 && setAndBlurBlank(getById('formGeral:formTabIdentificacao:cepProf'), profissionalCep)) {
      filled++;
      await wait(250);
    }
    const professionalMap = [
      ['formGeral:formTabIdentificacao:cnpjEmp', data.cnpj_emp],
      ['formGeral:formTabIdentificacao:razaoSocProf', data.razao_social_prof],
      ['formGeral:formTabIdentificacao:logradouroProf', data.endereco_prof],
      ['formGeral:formTabIdentificacao:numeroEndProf', data.numero_prof],
      ['formGeral:formTabIdentificacao:complEndProf', data.complemento_prof],
      ['formGeral:formTabIdentificacao:bairroEndProf', data.bairro_prof]
    ];
    professionalMap.forEach(([id, value]) => { if (setBlankValue(getById(id), value)) filled++; });
    if (setBlankValue(getById('formGeral:formTabIdentificacao:ufEndProf'), data.estado_prof)) {
      filled++;
      await wait(250);
    }
    if (setBlankValue(getById('formGeral:formTabIdentificacao:j_id286'), data.cidade_prof)) filled++;
    filled += setPhone('formGeral:formTabIdentificacao:dddComercialProf', 'formGeral:formTabIdentificacao:telComercialProf', [data.telefone_comercial]);

    const armas = Array.isArray(data.armas) ? data.armas : [];
    if (armas.length === 1) {
      const arma = armas[0];
      if (setBlankValue(getById('formGeral:formDadosArma:especieArma'), arma.tipo)) filled++;
      if (setBlankValue(getById('formGeral:formDadosArma:calibreArma'), arma.calibre)) filled++;
    }
    if (setBlankValue(getById('formGeral:formDeclaracaoNecessidade:j_id369:0:txtAreaAquisicao'), data.texto_necessidade)) filled++;
    if (setBlankValue(getById('formGeral:formDeclaracaoNecessidade:j_id369:1:txtAreaAquisicao'), data.texto_armazenamento_seguro)) filled++;

    return filled;
  };

  const fillRegistrationStart = (data) => {
    const documentInfo = choosePersonType(data, 'registration');
    let filled = documentInfo.filled || 0;
    if (setBlankValue(getByName('form-consulta-requerimento-registro:j_id57'), formatDocument(documentInfo.digits))) filled++;
    return filled;
  };

  const fill = async (data) => {
    if (location.hostname !== 'servicos.pf.gov.br') return 0;
    if (location.pathname.startsWith(ACQUISITION_PATH)) return await fillAcquisition(data);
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
