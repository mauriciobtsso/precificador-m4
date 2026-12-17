from datetime import date

from app.certidoes.declaracoes import gerar_declaracao
from app.certidoes.portal_catalog import PORTAIS, cliente_payload
from app.clientes.models import Arma, Cliente, ContatoCliente, EnderecoCliente
from app.estoque.models import ItemEstoque  # registra o alvo da relação Cliente.itens_fornecidos


def test_catalogo_contem_sete_portais_oficiais():
    assert set(PORTAIS) == {"stm", "mppi", "mpf", "tjpi", "tse", "cjf", "pc_pi"}
    assert all(item["url"].startswith("https://") for item in PORTAIS.values())


def test_payload_normaliza_dados_do_cliente():
    cliente = Cliente(id=42, nome="Ana Teste", documento="123.456.789-00", data_nascimento=date(1980, 1, 2), nome_mae="Maria")
    cliente.enderecos = [EnderecoCliente(tipo="residencial", cep="64000-000", logradouro="Rua A", numero="10", cidade="Teresina", estado="PI")]
    cliente.contatos = [ContatoCliente(tipo="email", valor="ana@example.com")]
    payload = cliente_payload(cliente)
    assert payload["cpf"] == "12345678900"
    assert payload["cep"] == "64000000"
    assert payload["data_nascimento"] == "1980-01-02"
    assert payload["email"] == "ana@example.com"


def test_payload_sinarm_inclui_sexo_endereco_profissional_e_dados_de_arma():
    cliente = Cliente(
        id=43,
        nome="Ana Teste",
        documento="12345678900",
        sexo="F",
        pais_nascimento="Brasil",
        uf_nascimento="PI",
        municipio_nascimento="Teresina",
        titulo_eleitoral="001234567890",
        procurador_ativo=True,
        procurador_nome="Procurador Teste",
        procurador_cpf="111.222.333-44",
        texto_necessidade="Texto fornecido pela cliente",
    )
    cliente.enderecos = [
        EnderecoCliente(tipo="profissional", cep="64000-001", logradouro="Rua Comercial", cidade="Teresina", estado="PI"),
        EnderecoCliente(tipo="residencial", cep="64000-000", logradouro="Rua Residencial", cidade="Teresina", estado="PI"),
    ]
    cliente.contatos = [ContatoCliente(tipo="telefone_comercial", valor="8633334444")]
    cliente.armas = [Arma(
        id=9, tipo="Pistola", calibre="9mm", marca="Marca Teste", modelo="Modelo X",
        numero_serie="ABC123", quantidade_canos="1", capacidade_tiros="15",
        numero_nota_fiscal="NF-100", cnpj_revendedor="12.345.678/0001-99",
    )]

    payload = cliente_payload(cliente)

    assert payload["sexo"] == "F"
    assert payload["cep"] == "64000000"
    assert payload["cep_prof"] == "64000001"
    assert payload["uf_nascimento"] == "PI"
    assert payload["titulo_eleitoral"] == "001234567890"
    assert payload["procurador_cpf"] == "11122233344"
    assert payload["texto_necessidade"] == "Texto fornecido pela cliente"
    assert payload["telefone_comercial"] == "8633334444"
    assert payload["armas"][0]["calibre"] == "9mm"
    assert payload["armas"][0]["cnpj_revendedor"] == "12345678000199"


def test_declaracoes_geram_pdf_com_cabecalho():
    cliente = Cliente(id=7, nome="Ana Teste", documento="12345678900")
    cliente.enderecos = [EnderecoCliente(tipo="residencial", logradouro="Rua A", numero="10", cidade="Teresina", estado="PI")]
    for tipo, titulo in (("residencia", "DECLARAÇÃO DE RESIDÊNCIA"), ("nao_inquerito", "DECLARAÇÃO DE NÃO RESPONDER A INQUÉRITO POLICIAL")):
        pdf = gerar_declaracao(cliente, tipo)
        assert pdf.startswith(b"%PDF")
        assert len(pdf) > 1000
