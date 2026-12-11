"""Testa a lista de WhatsApp contra um banco criado pelo próprio sellbird.

Precisa do sellbird instalado (com a correção de perfis sociais aplicada).
Rode da pasta prospeccao-saude:  python -m pytest -q tests
"""

import asyncio
import csv
import os
import sys
from urllib.parse import unquote

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import whatsapp_lista as W  # noqa: E402

pytest.importorskip("sellbird")
from sellbird.collectors import discover as D  # noqa: E402
from sellbird.config import load_config  # noqa: E402
from sellbird.models import Prospect  # noqa: E402
from sellbird.signals import SIGNAL_CATALOG, seed_signal_catalog  # noqa: E402
from sellbird.state import StateManager  # noqa: E402


class Fake(D.DiscoveryProvider):
    key, label, cost_note = "fake", "Fake", "free"

    def __init__(self, found):
        self.found = found

    def configured(self, env):
        return True

    def estimate(self, queries):
        return 0.0

    async def fetch(self, client, env, query):
        self.last_cost = 0.0
        return self.found


def negocio(**kw):
    kw.setdefault("provider", "fake")
    return D.Business(**kw)


async def montar_banco(caminho, monkeypatch):
    sm = StateManager(caminho)
    await sm.init_db()
    await seed_signal_catalog(sm)
    for sig in SIGNAL_CATALOG:
        await sm.set_signal_status(sig["code"], "confirmed")

    async def sem_geo(state, city, radius_km=40, client=None):
        return ""
    monkeypatch.setattr(D, "geocode_city", sem_geo)
    monkeypatch.setitem(D.PROVIDERS, "fake", Fake([
        negocio(name="Nutri Ana", website="https://instagram.com/nutriana",
                domain="instagram.com", external_id="m:1", has_website=True,
                phone="(19) 99876-5432", category="Nutricionista", location="Campinas",
                rating=4.9, review_count=180),
        negocio(name="Clínica Sem Site", external_id="m:2", has_website=False,
                phone="+55 19 3232-1010", category="Clínica médica", location="Campinas"),
        negocio(name="Clínica Com Site", domain="clinicacomsite.com.br",
                website="https://clinicacomsite.com.br", external_id="m:3",
                has_website=True, phone="19 98888-7777", category="Clínica odontológica"),
        negocio(name="Pediu Para Sair", external_id="m:4", has_website=False,
                phone="19 97777-6666", category="Clínica"),
        negocio(name="Bloqueado", external_id="m:5", has_website=False,
                phone="19 96666-5555", category="Clínica"),
        negocio(name="Sem Telefone", external_id="m:6", has_website=False,
                category="Clínica"),
    ]))
    await D.run_discovery(sm, load_config(), "fake",
                          [D.DiscoveryQuery(term="clínica", location="Campinas")])

    saiu = await sm.get_company_by_external_id("m:4")
    await sm.add_prospect(Prospect(id="", company_id=saiu.id, first_name="X",
                                   email="x@exemplo.com.br", status="opted_out"))
    recebeu = await sm.get_company_by_external_id("m:3")
    await sm.add_prospect(Prospect(id="", company_id=recebeu.id, first_name="Y",
                                   email="y@clinicacomsite.com.br", status="contacted"))

    import sqlite3
    with sqlite3.connect(caminho) as db:
        db.execute("INSERT INTO phone_blocks (phone, reason) VALUES (?, 'stop')",
                   ("+5519966665555",))


def ler(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def test_lista(tmp_path, monkeypatch):
    banco = str(tmp_path / "sellbird.db")
    asyncio.run(montar_banco(banco, monkeypatch))
    saida = str(tmp_path / "lista.csv")

    assert W.gerar(banco, saida, assinatura="Iago") == 3
    linhas = {r["clinica"]: r for r in ler(saida)}
    assert set(linhas) == {"Nutri Ana", "Clínica Sem Site", "Clínica Com Site"}

    ana = linhas["Nutri Ana"]
    assert ana["situacao_site"] == "só Instagram ou rede social"
    assert ana["tipo_telefone"] == "celular"
    assert ana["segmento"] == "nutricionistas"
    assert ana["nota_google"] == "4,9"
    assert ana["link_whatsapp"].startswith("https://wa.me/5519998765432?text=")
    texto = unquote(ana["link_whatsapp"].split("?text=")[1])
    assert texto == ana["mensagem"]
    assert "nota 4,9 e 180 avaliações" in texto
    assert "leva para o Instagram" in texto
    assert texto.endswith("Iago")
    assert "!" not in texto and "—" not in texto

    assert linhas["Clínica Sem Site"]["situacao_site"] == "sem site"
    assert linhas["Clínica Sem Site"]["tipo_telefone"] == "fixo"
    assert linhas["Clínica Com Site"]["ja_recebeu_email"] == "sim"
    assert linhas["Clínica Com Site"]["segmento"] == "dentistas"

    # Quem não tem site vem primeiro.
    assert ler(saida)[-1]["clinica"] == "Clínica Com Site"

    # Ninguém sai duas vezes, a não ser com --todas.
    assert W.gerar(banco, saida) == 0
    assert W.gerar(banco, saida, todas=True) == 3
    assert W.gerar(banco, saida, todas=True, so_celular=True) == 2


@pytest.mark.parametrize("bruto,esperado", [
    ("(11) 98765-4321", ("5511987654321", "celular")),
    ("+55 11 98765-4321", ("5511987654321", "celular")),
    ("011 3232-1010", ("551132321010", "fixo")),
    ("1234", ("", "")),
    ("", ("", "")),
])
def test_telefone(bruto, esperado):
    assert W.telefone_br(bruto) == esperado
