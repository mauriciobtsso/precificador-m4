# app/clientes/models.py  (VERSÃO ATUALIZADA — substitui o arquivo existente)
#
# MUDANÇAS vs versão anterior:
#   - ClienteAuthMixin adicionado: campos email_login, senha_hash, ativo_loja, email_verificado
#   - Nenhum import do Flask-Login — o cliente da loja NÃO é um "current_user" do Flask-Login
#   - Tudo mais permanece idêntico

from datetime import datetime
import re
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import validates

from app.extensions import db
from app.utils.datetime import now_local


def classificar_tipo_pessoa(documento):
    """Classifica CPF/CNPJ pelo número de dígitos, sem presumir outros formatos."""
    digitos = re.sub(r"\D", "", str(documento or ""))
    if len(digitos) == 11:
        return "Pessoa Física"
    if len(digitos) == 14:
        return "Pessoa Jurídica"
    return None


# =========================
# Cliente
# =========================
class Cliente(db.Model):
    __tablename__ = "clientes"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150))
    apelido = db.Column(db.String(100))
    razao_social = db.Column(db.String(150))

    # Dados pessoais
    sexo = db.Column(db.String(10))
    data_nascimento = db.Column(db.Date)
    profissao = db.Column(db.String(100))
    estado_civil = db.Column(db.String(50))
    escolaridade = db.Column(db.String(100))
    naturalidade = db.Column(db.String(100))
    nacionalidade = db.Column(db.String(100))
    nome_pai = db.Column(db.String(150))
    nome_mae = db.Column(db.String(150))
    matricula = db.Column(db.String(100))

    # Complementos opcionais para preenchimento assistido SINARM
    pais_nascimento = db.Column(db.String(100))
    uf_nascimento = db.Column(db.String(2))
    municipio_nascimento = db.Column(db.String(100))
    uf_rg_emissao = db.Column(db.String(2))
    titulo_eleitoral = db.Column(db.String(30))
    aposentado = db.Column(db.Boolean, default=False, nullable=False)
    categoria_sinarm = db.Column(db.String(100))
    procurador_ativo = db.Column(db.Boolean, default=False, nullable=False)
    procurador_nome = db.Column(db.String(150))
    procurador_cpf = db.Column(db.String(20))
    procurador_email = db.Column(db.String(150))
    cnpj_emp = db.Column(db.String(20))
    razao_social_prof = db.Column(db.String(150))
    texto_necessidade = db.Column(db.Text)
    texto_armazenamento_seguro = db.Column(db.Text)

    # Documentos principais
    documento = db.Column(db.String(30), unique=True)  # CPF
    tipo_pessoa = db.Column(db.String(20), nullable=True)
    codigo_uf_nascimento = db.Column(db.String(20), nullable=True)
    codigo_cidade_nascimento = db.Column(db.String(20), nullable=True)
    codigo_estado_civil = db.Column(db.String(20), nullable=True)
    rg = db.Column(db.String(30))
    rg_emissor = db.Column(db.String(100))
    rg_data_emissao = db.Column(db.Date)
    cnh = db.Column(db.String(30))

    # Registros (CR, SIGMA, SINARM)
    cr = db.Column(db.String(30))
    cr_emissor = db.Column(db.String(100))
    data_validade_cr = db.Column(db.Date)
    sigma = db.Column(db.String(50))
    sinarm = db.Column(db.String(50))
    inscricao_estadual = db.Column(db.String(50))
    inscricao_municipal = db.Column(db.String(50))

    # -------------------------------------------------------
    # NOVO: Autenticação exclusiva do e-commerce
    # Estes campos NÃO interferem no login administrativo.
    # -------------------------------------------------------
    email_login = db.Column(db.String(150), unique=True, nullable=True, index=True)
    senha_hash = db.Column(db.String(256), nullable=True)
    ativo_loja = db.Column(db.Boolean, default=True, nullable=False)
    email_verificado = db.Column(db.Boolean, default=False, nullable=False)
    loja_criado_em = db.Column(db.DateTime, nullable=True)
    # -------------------------------------------------------

    @validates("documento")
    def _classificar_documento(self, _chave, valor):
        self.tipo_pessoa = classificar_tipo_pessoa(valor)
        return valor

    # Flags
    cac = db.Column(db.Boolean, default=False)
    filiado = db.Column(db.Boolean, default=False)
    policial = db.Column(db.Boolean, default=False)
    bombeiro = db.Column(db.Boolean, default=False)
    militar = db.Column(db.Boolean, default=False)
    iat = db.Column(db.Boolean, default=False)
    psicologo = db.Column(db.Boolean, default=False)
    atirador_n1 = db.Column(db.Boolean, default=False)
    atirador_n2 = db.Column(db.Boolean, default=False)
    atirador_n3 = db.Column(db.Boolean, default=False)

    # Controle
    created_at = db.Column(db.DateTime, default=now_local)
    updated_at = db.Column(db.DateTime, default=now_local, onupdate=now_local)

    # Relacionamentos (idênticos à versão anterior)
    documentos = db.relationship("Documento", back_populates="cliente", cascade="all, delete-orphan")
    armas = db.relationship("Arma", back_populates="cliente", cascade="all, delete-orphan")
    comunicacoes = db.relationship("Comunicacao", back_populates="cliente", cascade="all, delete-orphan")
    processos = db.relationship("Processo", back_populates="cliente", cascade="all, delete-orphan")
    vendas = db.relationship("Venda", back_populates="cliente", cascade="all, delete-orphan")
    enderecos = db.relationship("EnderecoCliente", back_populates="cliente", cascade="all, delete-orphan", lazy="select")
    contatos = db.relationship("ContatoCliente", back_populates="cliente", cascade="all, delete-orphan", lazy="select")
    certidoes = db.relationship("Certidao", back_populates="cliente", cascade="all, delete-orphan", lazy="select")
    dados_declaracao_residencia = db.relationship(
        "DadosDeclaracaoResidencia",
        back_populates="cliente",
        cascade="all, delete-orphan",
        uselist=False,
    )
    itens_fornecidos = db.relationship("ItemEstoque", back_populates="fornecedor", lazy="dynamic")

    # ----------------------------------------------------------
    # Métodos de autenticação da loja (sem Flask-Login)
    # ----------------------------------------------------------
    def set_senha(self, senha: str):
        """Define a senha para acesso ao e-commerce."""
        self.senha_hash = generate_password_hash(senha)

    def check_senha(self, senha: str) -> bool:
        """Verifica a senha do e-commerce."""
        if not self.senha_hash:
            return False
        return check_password_hash(self.senha_hash, senha)

    @property
    def pode_logar_loja(self) -> bool:
        """Verdadeiro se o cliente tem acesso habilitado ao e-commerce."""
        return bool(self.email_login and self.senha_hash and self.ativo_loja)

    def __repr__(self):
        return f"<Cliente {self.id} - {self.nome}>"


class DadosDeclaracaoResidencia(db.Model):
    """Últimos dados de residência preenchidos para gerar declaração do cliente."""
    __tablename__ = "clientes_declaracoes_residencia"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(
        db.Integer,
        db.ForeignKey("clientes.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    proprietario_nome = db.Column(db.String(180), nullable=False)
    proprietario_documento = db.Column(db.String(30), nullable=False)
    proprietario_rg = db.Column(db.String(50), nullable=False)
    proprietario_rg_emissor = db.Column(db.String(50), nullable=False)
    proprietario_endereco = db.Column(db.String(400), nullable=False)
    cliente_endereco = db.Column(db.String(400), nullable=False)
    vinculo = db.Column(db.String(100), nullable=False)
    local = db.Column(db.String(120), nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=now_local)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=now_local,
        onupdate=now_local,
    )

    cliente = db.relationship("Cliente", back_populates="dados_declaracao_residencia")


# =========================
# Endereço (sem alterações)
# =========================
class EnderecoCliente(db.Model):
    __tablename__ = "clientes_enderecos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)

    cep = db.Column(db.String(20))
    logradouro = db.Column(db.String(255))
    numero = db.Column(db.String(20))
    complemento = db.Column(db.String(100))
    bairro = db.Column(db.String(100))
    cidade = db.Column(db.String(100))
    estado = db.Column(db.String(50))
    codigo_estado = db.Column(db.String(20), nullable=True)
    codigo_cidade = db.Column(db.String(20), nullable=True)
    tipo = db.Column(db.String(50), default="residencial")

    created_at = db.Column(db.DateTime, default=now_local)
    updated_at = db.Column(db.DateTime, default=now_local, onupdate=now_local)

    cliente = db.relationship("Cliente", back_populates="enderecos")

    def __repr__(self):
        return f"<EnderecoCliente {self.tipo} - {self.logradouro}, {self.numero}>"


# =========================
# Contato (sem alterações)
# =========================
class ContatoCliente(db.Model):
    __tablename__ = "clientes_contatos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)

    tipo = db.Column(db.String(50))
    valor = db.Column(db.String(150))

    created_at = db.Column(db.DateTime, default=now_local)
    updated_at = db.Column(db.DateTime, default=now_local, onupdate=now_local)

    cliente = db.relationship("Cliente", back_populates="contatos")

    def __repr__(self):
        return f"<ContatoCliente {self.tipo}: {self.valor}>"


# =========================
# Documento (sem alterações)
# =========================
class Documento(db.Model):
    __tablename__ = "documentos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False, index=True)

    tipo = db.Column(db.String(50), nullable=False)
    categoria = db.Column(db.String(50), nullable=True, index=True)
    emissor = db.Column(db.String(50), nullable=True)
    numero_documento = db.Column(db.String(100), nullable=True, index=True)
    data_emissao = db.Column(db.Date, nullable=True)
    data_validade = db.Column(db.Date, nullable=True)
    validade_indeterminada = db.Column(db.Boolean, default=False, nullable=False)

    nome_original = db.Column(db.Text)
    caminho_arquivo = db.Column(db.Text, nullable=False)
    mime_type = db.Column(db.String(100))
    data_upload = db.Column(db.DateTime, default=now_local)
    observacoes = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, nullable=False, default=now_local)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_local, onupdate=now_local)

    cliente = db.relationship("Cliente", back_populates="documentos", lazy="joined")

    def __repr__(self):
        return f"<Documento id={self.id} tipo={self.tipo} cliente={self.cliente_id}>"

    @property
    def arquivo_enviado(self) -> bool:
        return bool(self.caminho_arquivo)

    @property
    def esta_vencido(self) -> bool:
        if self.data_validade and not self.validade_indeterminada:
            return self.data_validade < now_local().date()
        return False

    @property
    def dias_para_vencer(self):
        if self.data_validade and not self.validade_indeterminada:
            return (self.data_validade - now_local().date()).days
        return None


# =========================
# Arma (sem alterações)
# =========================
class Arma(db.Model):
    __tablename__ = "armas"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)

    tipo = db.Column(db.String(50))
    funcionamento = db.Column(db.String(50))
    marca = db.Column(db.String(100))
    modelo = db.Column(db.String(100))
    calibre = db.Column(db.String(50))
    numero_serie = db.Column(db.String(100), unique=True)
    emissor_craf = db.Column(db.String(50))
    numero_sigma = db.Column(db.String(50))
    categoria_adquirente = db.Column(db.String(60))
    validade_indeterminada = db.Column(db.Boolean, default=False)
    data_validade_craf = db.Column(db.Date)
    caminho_craf = db.Column(db.Text)
    data_aquisicao = db.Column(db.Date, nullable=True)
    quantidade_canos = db.Column(db.String(20))
    capacidade_tiros = db.Column(db.String(20))
    quantidade_raias = db.Column(db.String(20))
    numero_nota_fiscal = db.Column(db.String(100))
    cnpj_revendedor = db.Column(db.String(20))
    razao_social_revendedor = db.Column(db.String(150))
    pais_fabricacao = db.Column(db.String(100))
    comprimento_cano = db.Column(db.String(30))
    unidade_comprimento_cano = db.Column(db.String(20))
    tipo_alma = db.Column(db.String(50))
    sentido_raias = db.Column(db.String(50))
    acabamento = db.Column(db.String(100))
    data_nota_fiscal = db.Column(db.Date)

    created_at = db.Column(db.DateTime, default=now_local)
    updated_at = db.Column(db.DateTime, default=now_local, onupdate=now_local)

    cliente = db.relationship("Cliente", back_populates="armas")

    def __repr__(self):
        return f"<Arma {self.modelo or ''} - {self.numero_serie}>"


# =========================
# Comunicação (sem alterações)
# =========================
class Comunicacao(db.Model):
    __tablename__ = "comunicacoes"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    assunto = db.Column(db.String(150))
    mensagem = db.Column(db.Text, nullable=False)
    data = db.Column(db.DateTime, default=now_local)

    cliente = db.relationship("Cliente", back_populates="comunicacoes")

    def __repr__(self):
        return f"<Comunicacao {self.tipo} - Cliente {self.cliente_id}>"


# =========================
# Processo (sem alterações)
# =========================
class Processo(db.Model):
    __tablename__ = "processos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False)
    tipo = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(50), default="em_andamento")
    descricao = db.Column(db.Text)
    data = db.Column(db.DateTime, default=now_local)

    cliente = db.relationship("Cliente", back_populates="processos")

    def __repr__(self):
        return f"<Processo {self.tipo} - {self.status}>"
