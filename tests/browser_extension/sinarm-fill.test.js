const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const scriptPath = path.join(__dirname, '../../browser_extension/m4-certidoes/sinarm-fill.js');
const source = fs.readFileSync(scriptPath, 'utf8');

class FakeControl {
  constructor({tagName = 'INPUT', type = 'text', id = '', name = '', value = '', checked = false, visible = true, options = []} = {}) {
    this.tagName = tagName;
    this.type = type;
    this.id = id;
    this.name = name;
    this._value = value;
    this.checked = checked;
    this.disabled = false;
    this.readOnly = false;
    this.options = options;
    this.events = [];
    this.visible = visible;
  }
  get value() { return this._value; }
  set value(value) { this._value = String(value ?? ''); }
  getClientRects() { return this.visible ? [{}] : []; }
  getAttribute() { return null; }
  dispatchEvent(event) { this.events.push(event.type); return true; }
}
class FakeInput extends FakeControl {}
class FakeSelect extends FakeControl {}
class FakeTextarea extends FakeControl {}

function makeContext(fields, pathname, data, savedAt = Date.now()) {
  const listeners = [];
  const context = {
    document: {
      getElementById(id) { return fields.find((field) => field.id === id) || null; },
      getElementsByName(name) { return fields.filter((field) => field.name === name); }
    },
    location: {hostname: 'servicos.pf.gov.br', pathname},
    HTMLInputElement: FakeInput,
    HTMLSelectElement: FakeSelect,
    HTMLTextAreaElement: FakeTextarea,
    Event: class { constructor(type, options) { this.type = type; this.bubbles = Boolean(options?.bubbles); } },
    Date,
    chrome: {
      storage: {local: {
        async get() { return {m4ClienteSelecionado: data, m4ClienteSelecionadoEm: savedAt}; },
        async remove() {}
      }},
      runtime: {onMessage: {addListener(listener) { listeners.push(listener); }}}
    }
  };
  vm.runInNewContext(source, context, {filename: scriptPath});
  return listeners;
}

async function fillOn(pathname, fields, payload) {
  const listeners = makeContext(fields, pathname, payload);
  assert.equal(listeners.length, 1);
  return new Promise((resolve) => {
    const keepsChannelOpen = listeners[0]({type: 'M4_SINARM_FILL_NOW'}, {}, resolve);
    assert.equal(keepsChannelOpen, true);
  });
}

const field = (id, value = '', extra = {}) => new FakeInput({id, value, ...extra});

const aquisicaoPrefix = 'formGeral:formTabIdentificacao:';

test('Aquisição classifica CPF como Pessoa Física, preenche campos mapeados vazios e preserva dados já digitados', async () => {
  const tipoPf = field(`${aquisicaoPrefix}tipoPessoa:0`, '', {type: 'radio'});
  const tipoPj = field(`${aquisicaoPrefix}tipoPessoa:1`, '', {type: 'radio'});
  const nome = field(`${aquisicaoPrefix}nomePF`, 'NOME JÁ INFORMADO');
  const cpf = field(`${aquisicaoPrefix}numeroCPF`);
  const pai = field(`${aquisicaoPrefix}nomePaiPf`);
  const nascimento = field(`${aquisicaoPrefix}dataNascInputDate`);
  const cep = field(`${aquisicaoPrefix}cepRes`);
  const logradouro = field(`${aquisicaoPrefix}logradouroRes`);
  const ddd = field(`${aquisicaoPrefix}dddTelCelRes`);
  const telefone = field(`${aquisicaoPrefix}telCelRes`);
  const captcha = field('formGeral:captcha');
  const checkbox = field('formGeral:termoResponsabilidade:declaracaoVeracidade', '', {type: 'checkbox'});
  const fields = [tipoPf, tipoPj, nome, cpf, pai, nascimento, cep, logradouro, ddd, telefone, captcha, checkbox];
  const payload = {
    id: 1, cpf: '12345678900', nome: 'NOME DE TESTE', nome_pai: 'PAI DE TESTE',
    data_nascimento: '1980-04-03', cep: '64000000', logradouro: 'RUA TESTE', celular: '86999998888'
  };

  const response = await fillOn('/sinarm-internet/faces/publico/incluirReqAquisicaoArmaFogo/incluirReqAquisicaoArmaFogo.seam', fields, payload);
  assert.equal(response.ok, true);
  assert.equal(tipoPf.checked, true);
  assert.equal(tipoPj.checked, false);
  assert.equal(cpf.value, '123.456.789-00');
  assert.equal(nome.value, 'NOME JÁ INFORMADO', 'não sobrescreve valor existente');
  assert.equal(pai.value, 'PAI DE TESTE');
  assert.equal(nascimento.value, '03/04/1980');
  assert.equal(cep.value, '64000000');
  assert.equal(logradouro.value, 'RUA TESTE');
  assert.equal(ddd.value, '86');
  assert.equal(telefone.value, '999998888');
  assert.equal(captcha.value, '');
  assert.equal(checkbox.checked, false);
});

test('Registro classifica CNPJ como Pessoa Jurídica e só preenche o documento no início do fluxo', async () => {
  const tipoPf = field('form-consulta-requerimento-registro:tipoPessoa:0', '', {type: 'radio'});
  const tipoPj = field('form-consulta-requerimento-registro:tipoPessoa:1', '', {type: 'radio'});
  const documento = field('', '', {name: 'form-consulta-requerimento-registro:j_id57'});
  const codigo = field('', '', {name: 'form-consulta-requerimento-registro:j_id83'});
  const captcha = field('form-consulta-requerimento-registro:captcha');
  const pesquisar = field('form-consulta-requerimento-registro:btPesquisar', '', {type: 'submit'});
  const fields = [tipoPf, tipoPj, documento, codigo, captcha, pesquisar];

  const response = await fillOn('/sinarm-internet/faces/publico/incluirReqRegistroArmaFogo/consultarRequerimentoRegistro.seam', fields, {
    id: 2, cpf: '12345678000199', documento: '12.345.678/0001-99'
  });
  assert.equal(response.ok, true);
  assert.equal(tipoPj.checked, true);
  assert.equal(documento.value, '12.345.678/0001-99');
  assert.equal(codigo.value, '', 'código da autorização permanece para entrada manual');
  assert.equal(captcha.value, '', 'CAPTCHA nunca é preenchido');
  assert.equal(pesquisar.value, '', 'pesquisa nunca é acionada');
});

test('Aquisição ignora documentos que não sejam CPF ou CNPJ e não toca em termos', async () => {
  const tipoPf = field(`${aquisicaoPrefix}tipoPessoa:0`, '', {type: 'radio'});
  const tipoPj = field(`${aquisicaoPrefix}tipoPessoa:1`, '', {type: 'radio'});
  const captcha = field('formGeral:captcha');
  const checkbox = field('formGeral:termoResponsabilidade:declaracaoVeracidade', '', {type: 'checkbox'});
  const response = await fillOn('/sinarm-internet/faces/publico/incluirReqAquisicaoArmaFogo/incluirReqAquisicaoArmaFogo.seam', [tipoPf, tipoPj, captcha, checkbox], {
    id: 3, cpf: '12345', nome: 'DADO'
  });
  assert.equal(response.ok, false);
  assert.equal(response.filled, 0);
  assert.equal(tipoPf.checked, false);
  assert.equal(tipoPj.checked, false);
  assert.equal(captcha.value, '');
  assert.equal(checkbox.checked, false);
});
