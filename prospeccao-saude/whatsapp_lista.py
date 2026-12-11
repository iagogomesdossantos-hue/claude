#!/usr/bin/env python3
"""Lista de WhatsApp: clínicas encontradas pelo sellbird, com mensagem pronta.

Lê o banco do sellbird (data/sellbird.db) e gera uma planilha CSV com uma
linha por clínica que tem telefone: nome, cidade, situação do site, nota no
Google, o link do WhatsApp com a mensagem já escrita, e se ela já recebeu
e-mail. Você abre a planilha, clica no link e envia pelo seu WhatsApp.

Nada é enviado por este script. Ele só lê o banco e escreve a planilha.

Uso:
    python whatsapp_lista.py --banco ~/sellbird/data/sellbird.db --assinatura Iago

Cada clínica sai uma vez só: as que já foram exportadas ficam anotadas em
whatsapp_exportados.txt, ao lado do banco. Use --todas para exportar de novo.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sqlite3
import sys
from urllib.parse import quote

# Quem já respondeu, marcou reunião ou pediu para sair não entra na lista.
FORA_DA_LISTA = {"replied", "opted_out", "lost", "meeting", "closed"}
JA_RECEBEU_EMAIL = {"contacted"}

SOCIAL = re.compile(r"instagram\.com|facebook\.com|fb\.com|fb\.me|tiktok\.com|"
                    r"wa\.me|whatsapp\.com|linktr\.ee|beacons\.ai|bio\.link|linkin\.bio", re.I)

COLUNAS = [
    "clinica", "cidade", "segmento", "telefone", "tipo_telefone", "situacao_site",
    "nota_google", "avaliacoes", "ja_recebeu_email", "link_whatsapp",
    "mensagem", "instagram_ou_site", "enviado",
]


def telefone_br(bruto: str) -> tuple[str, str]:
    """(número para o wa.me, 'celular' ou 'fixo'), ou ('', '') se não for do Brasil."""
    digitos = re.sub(r"\D", "", bruto or "")
    if digitos.startswith("0"):
        digitos = digitos.lstrip("0")
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) not in (10, 11):
        return "", ""
    numero = digitos[2:]
    tipo = "celular" if len(numero) == 9 and numero.startswith("9") else "fixo"
    return "55" + digitos, tipo


def segmento(categoria: str) -> str:
    c = (categoria or "").lower()
    if "nutri" in c:
        return "nutricionistas"
    if "odont" in c or "dent" in c:
        return "dentistas"
    if "hospital" in c:
        return "hospitais"
    if "psic" in c:
        return "psicólogos"
    if "fisio" in c:
        return "fisioterapeutas"
    if "médic" in c or "medic" in c or "doctor" in c or "physician" in c:
        return "médicos"
    return "clínicas e consultórios"


def situacao(site: str, sinais: dict) -> str:
    if site and SOCIAL.search(site):
        return "só Instagram ou rede social"
    if sinais.get("NO_WEBSITE") or not site:
        return "sem site"
    if sinais.get("NO_ONLINE_BOOKING"):
        return "site sem agendamento online"
    if sinais.get("BLOG_STALE"):
        return "site sem atualização"
    return "tem site"


def mensagem(nome: str, seg: str, sit: str, nota, avaliacoes, assinatura: str) -> str:
    elogio = ""
    if nota and avaliacoes and float(nota) >= 4.5 and int(avaliacoes) >= 20:
        nota_txt = f"{float(nota):.1f}".replace(".", ",")
        elogio = f" com nota {nota_txt} e {int(avaliacoes)} avaliações"
    abertura = f"Olá, tudo bem? Encontrei a {nome} no Google{elogio}"
    if sit == "só Instagram ou rede social":
        meio = (". Vi que o link do site no perfil leva para o Instagram, então quem "
                "pesquisa no Google não consegue ver os serviços nem marcar consulta direto.")
    elif sit == "sem site":
        meio = (". Vi que o perfil ainda não tem um site, então quem pesquisa no Google "
                "não consegue ver os serviços nem marcar consulta direto.")
    elif sit == "site sem agendamento online":
        meio = ". Olhei o site e não encontrei uma forma de agendar consulta online."
    elif sit == "site sem atualização":
        meio = ". Olhei o site e ele parece estar sem atualização há um tempo."
    else:
        meio = "."
    oferta = (f" Eu faço sites para {seg} com agendamento pelo WhatsApp. "
              "Posso te mandar um exemplo?")
    fim = f"\n\n{assinatura}" if assinatura else ""
    return abertura + meio + oferta + fim


def ler_sinais(db: sqlite3.Connection) -> dict[str, dict[str, float]]:
    """O valor mais recente de cada sinal, por empresa."""
    sinais: dict[str, dict[str, float]] = {}
    for empresa, codigo, valor in db.execute(
        "SELECT company_id, signal_code, value_num FROM observations "
        "WHERE company_id != '' ORDER BY observed_at"
    ):
        sinais.setdefault(empresa, {})[codigo] = valor if valor is not None else 1.0
    return sinais


def ler_status(db: sqlite3.Connection) -> dict[str, set[str]]:
    status: dict[str, set[str]] = {}
    for empresa, st in db.execute(
        "SELECT company_id, status FROM prospects WHERE company_id != ''"
    ):
        status.setdefault(empresa, set()).add(st or "")
    return status


def bloqueados(db: sqlite3.Connection) -> tuple[set[str], set[str]]:
    """Telefones que pediram para sair e domínios bloqueados."""
    fones, dominios = set(), set()
    try:
        for (fone,) in db.execute("SELECT phone FROM phone_blocks"):
            numero, _ = telefone_br(fone)
            if numero:
                fones.add(numero)
    except sqlite3.OperationalError:
        pass
    try:
        for (valor,) in db.execute("SELECT value FROM suppressions WHERE kind = 'domain'"):
            dominios.add((valor or "").lower())
    except sqlite3.OperationalError:
        pass
    return fones, dominios


def gerar(banco: str, saida: str, assinatura: str = "", todas: bool = False,
          so_celular: bool = False) -> int:
    """Escreve a planilha e devolve quantas clínicas entraram."""
    exportados_arq = os.path.join(os.path.dirname(os.path.abspath(banco)),
                                  "whatsapp_exportados.txt")
    exportados: set[str] = set()
    if not todas and os.path.exists(exportados_arq):
        with open(exportados_arq, encoding="utf-8") as f:
            exportados = {linha.strip() for linha in f if linha.strip()}

    db = sqlite3.connect(f"file:{banco}?mode=ro", uri=True)
    try:
        sinais = ler_sinais(db)
        status = ler_status(db)
        fones_bloq, dominios_bloq = bloqueados(db)
        empresas = db.execute(
            "SELECT id, name, domain, website, phone, location, industry FROM companies "
            "ORDER BY created_at"
        ).fetchall()
    finally:
        db.close()

    linhas, novos = [], []
    for cid, nome, dominio, site, fone, cidade, categoria in empresas:
        numero, tipo = telefone_br(fone)
        if not numero or numero in exportados or numero in fones_bloq:
            continue
        if so_celular and tipo != "celular":
            continue
        if dominio and dominio.lower() in dominios_bloq:
            continue
        st = status.get(cid, set())
        if st & FORA_DA_LISTA:
            continue
        s = sinais.get(cid, {})
        sit = situacao(site or "", s)
        seg = segmento(categoria)
        nota, aval = s.get("REVIEW_RATING"), s.get("REVIEW_COUNT")
        texto = mensagem(nome or "sua clínica", seg, sit, nota, aval, assinatura)
        linhas.append({
            "clinica": nome,
            "cidade": cidade,
            "segmento": seg,
            "telefone": fone,
            "tipo_telefone": tipo,
            "situacao_site": sit,
            "nota_google": f"{nota:.1f}".replace(".", ",") if nota else "",
            "avaliacoes": int(aval) if aval else "",
            "ja_recebeu_email": "sim" if st & JA_RECEBEU_EMAIL else "não",
            "link_whatsapp": f"https://wa.me/{numero}?text={quote(texto)}",
            "mensagem": texto,
            "instagram_ou_site": site,
            "enviado": "",
        })
        novos.append(numero)

    # Quem não tem site vem primeiro: são os melhores clientes.
    ordem = {"sem site": 0, "só Instagram ou rede social": 0,
             "site sem agendamento online": 1, "site sem atualização": 2, "tem site": 3}
    linhas.sort(key=lambda r: (ordem.get(r["situacao_site"], 9),
                               r["tipo_telefone"] != "celular"))

    # utf-8-sig e ponto e vírgula: abre certo no Excel em português.
    with open(saida, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=";")
        w.writeheader()
        w.writerows(linhas)

    if novos and not todas:
        with open(exportados_arq, "a", encoding="utf-8") as f:
            f.writelines(n + "\n" for n in novos)
    return len(linhas)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Gera a lista de WhatsApp das clínicas.")
    p.add_argument("--banco", default="data/sellbird.db",
                   help="caminho do banco do sellbird (padrão: data/sellbird.db)")
    p.add_argument("--saida", default="whatsapp_clinicas.csv",
                   help="arquivo da planilha (padrão: whatsapp_clinicas.csv)")
    p.add_argument("--assinatura", default="", help="seu nome, no fim da mensagem")
    p.add_argument("--todas", action="store_true",
                   help="inclui também as clínicas já exportadas antes")
    p.add_argument("--so-celular", action="store_true",
                   help="só números de celular (fixo pode não ter WhatsApp)")
    a = p.parse_args(argv)
    if not os.path.exists(a.banco):
        print(f"Não achei o banco em {a.banco}. Rode o sellbird antes, ou use --banco.",
              file=sys.stderr)
        return 1
    n = gerar(a.banco, a.saida, a.assinatura, a.todas, a.so_celular)
    print(f"{n} clínica(s) na planilha {a.saida}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
