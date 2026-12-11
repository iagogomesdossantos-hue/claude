#!/usr/bin/env bash
# Instala o sellbird já adaptado para vender sites para a área da saúde.
#
# Uso (no Mac ou Linux, num terminal, dentro da pasta prospeccao-saude):
#   bash instalar.sh            instala em ~/sellbird
#   bash instalar.sh /outra/pasta
#
# O que ele faz:
#   1. baixa o sellbird na versão testada;
#   2. aplica as correções para o Brasil (Instagram como site, "pare de enviar"
#      em português);
#   3. instala o sellbird num ambiente Python próprio;
#   4. copia a configuração, as regras de escrita e o gerador da lista de
#      WhatsApp, sem apagar nada que você já tenha mudado.
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
DESTINO="${1:-$HOME/sellbird}"
VERSAO="b9787e43dd06f75fb000b42aab8cd611fd93abb4"   # versão em que as correções foram testadas

PY="$(command -v python3.12 || command -v python3.11 || command -v python3 || true)"
if [ -z "$PY" ]; then
  echo "Não achei o Python. Instale o Python 3.11 ou mais novo e rode de novo." >&2
  exit 1
fi
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "O sellbird precisa do Python 3.11 ou mais novo (achei $("$PY" --version))." >&2
  exit 1
fi

if [ ! -d "$DESTINO/.git" ]; then
  echo "Baixando o sellbird em $DESTINO ..."
  git clone https://github.com/ethanplusai/sellbird "$DESTINO"
fi
cd "$DESTINO"
git fetch --quiet origin "$VERSAO" 2>/dev/null || git fetch --quiet origin
if [ -z "$(git status --porcelain --untracked-files=no)" ]; then
  git checkout --quiet "$VERSAO"
fi

for p in "$AQUI"/patches/*.patch; do
  if git apply --check "$p" 2>/dev/null; then
    git apply "$p"
    echo "Correção aplicada: $(basename "$p")"
  elif git apply --reverse --check "$p" 2>/dev/null; then
    echo "Correção já estava aplicada: $(basename "$p")"
  else
    echo "Não consegui aplicar $(basename "$p"). A pasta $DESTINO tem mudanças suas?" >&2
    exit 1
  fi
done

if [ ! -d .venv ]; then
  "$PY" -m venv .venv
fi
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -e ".[dev]"

copiar() {  # copia só se ainda não existir, para não apagar o que você editou
  if [ -e "$2" ]; then
    echo "Mantive o seu $2 (já existia)."
  else
    mkdir -p "$(dirname "$2")"
    cp "$1" "$2"
    echo "Criado: $2"
  fi
}
copiar "$AQUI/config/sellbird.local.yaml" sellbird.local.yaml
copiar "$AQUI/skills/email_rules.md" skills/email_rules.md
copiar "$AQUI/skills/product_knowledge.md" skills/product_knowledge.md
cp "$AQUI/whatsapp_lista.py" whatsapp_lista.py

# E-mail da Hostinger. Só cria o .env se ele ainda não existe; a senha você
# coloca depois, direto no arquivo (nunca mande a senha para ninguém).
if [ ! -e .env ]; then
  cp .env.example .env
  sed -i.bak \
    -e 's|^SMTP_HOST=.*|SMTP_HOST=smtp.hostinger.com|' \
    -e 's|^SMTP_PORT=.*|SMTP_PORT=465|' \
    -e 's|^SMTP_USERNAME=.*|SMTP_USERNAME=iagogomes@studiolumes.com.br|' \
    -e 's|^IMAP_HOST=.*|IMAP_HOST=imap.hostinger.com|' \
    -e 's|^IMAP_PORT=.*|IMAP_PORT=993|' \
    -e 's|^IMAP_USERNAME=.*|IMAP_USERNAME=iagogomes@studiolumes.com.br|' \
    .env && rm -f .env.bak
  echo "Criado: .env (falta a senha do e-mail em SMTP_PASSWORD e IMAP_PASSWORD)"
else
  echo "Mantive o seu .env (já existia)."
fi

echo
echo "Pronto. Próximos passos estão no LEIA-ME.md, a partir do passo 2."
echo "Para usar o sellbird, entre na pasta e ative o ambiente:"
echo "  cd $DESTINO && source .venv/bin/activate"
