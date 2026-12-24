import pytest

from radar.classify import CATEGORIAS, classify, normalize_text


@pytest.mark.parametrize(
    ("objeto", "esperado"),
    [
        ("Aquisição de gêneros alimentícios para merenda escolar", "alimentacao"),
        ("Contratação de serviços de limpeza e higienização predial", "limpeza"),
        ("Reforma e ampliação da escola municipal", "obras-e-reformas"),
        ("Pavimentação asfáltica de ruas", "obras-e-reformas"),
        ("Aquisição de notebooks, impressoras e toner", "ti-e-informatica"),
        ("Registro de preços de medicamentos e insumos hospitalares", "saude"),
        ("Fornecimento de combustível diesel e gasolina para a frota", "veiculos-e-combustivel"),
        ("Material de escritório: papel A4, caneta e grampeador", "material-de-escritorio"),
        ("Organização de evento com palco e sonorização", "eventos"),
        ("Serviços de vigilância e portaria com mão de obra dedicada", "servicos-gerais"),
        ("Arbitragem de jogos do campeonato municipal", "eventos"),
        ("Inscrições para curso de capacitação", "servicos-gerais"),
        ("Aquisição de brinquedos pedagógicos", "outros"),
    ],
)
def test_categorias(objeto, esperado):
    assert classify(objeto)[0] == esperado


def test_devolve_palavras_que_casaram():
    slug, palavras = classify("Aquisição de medicamentos e luvas")
    assert slug == "saude"
    assert {"medic", "luva"} <= set(palavras)


def test_casa_so_no_inicio_da_palavra():
    # "sistema" não deve casar "ti" por substring de outra palavra; "carne" não casa "descarnecer"
    assert classify("descarnecer")[0] == "outros"


def test_vazio_e_acentos():
    assert classify("") == ("outros", [])
    assert normalize_text("Ação") == " acao "


def test_slugs_validos():
    assert classify("diesel")[0] in CATEGORIAS
