# Prospecção de sites para a área da saúde

Um agente que encontra clínicas, consultórios, médicos, dentistas,
nutricionistas e hospitais que **não têm site** (ou têm um site fraco),
escreve um e-mail personalizado para cada um, e monta uma planilha com o
WhatsApp de cada clínica e a mensagem pronta para você enviar.

Ele é feito em cima do [sellbird](https://github.com/ethanplusai/sellbird),
um programa gratuito que roda no seu computador e usa a sua assinatura do
Claude. **Nada é enviado sem a sua aprovação.**

## Como funciona

1. **Encontra as clínicas** no Google Maps, por cidade e tipo
   ("nutricionista em Campinas"). Guarda telefone, nota no Google, número de
   avaliações e se tem site.
2. **Separa as melhores:** sem site, com o Instagram no lugar do site,
   site sem agendamento online, site parado.
3. **E-mail:** quando a clínica tem site, procura o e-mail de quem decide,
   confere se ele existe, e escreve um e-mail curto em português citando um
   fato real da clínica. O e-mail espera a sua aprovação.
4. **WhatsApp:** a planilha `whatsapp_clinicas.csv` traz cada clínica com
   telefone, a situação do site e um link. Você clica no link, o WhatsApp
   abre com a mensagem escrita, e você envia.
5. **Respostas:** o agente lê as respostas dos e-mails, para de escrever para
   toda a clínica quando alguém responde, e nunca mais escreve para quem pede
   para sair.

## O que já está pronto

- Configuração para o nicho da saúde, em português (`config/sellbird.local.yaml`).
- Regras de escrita em português, com os cuidados do CFM, CFO e CFN
  (`skills/email_rules.md`).
- Conhecimento do produto (`skills/product_knowledge.md`).
- Gerador da planilha de WhatsApp (`whatsapp_lista.py`).
- Duas correções no sellbird para o Brasil (`patches/`):
  - **Instagram como site:** no Brasil muitas clínicas põem o Instagram ou o
    WhatsApp no lugar do site no Google Maps. O sellbird jogava essas
    clínicas fora. Agora elas entram como "sem site", que são justamente as
    melhores para você.
  - **"Pare de enviar" em português:** o sellbird reconhecia pedidos para
    sair em inglês, espanhol, francês e hebraico. Agora reconhece também
    "me descadastre", "não tenho interesse", "não, obrigado", "pare de me
    mandar" e outros. Isso é importante para a LGPD.
- Testes automáticos de tudo isso (todos passando).

## O que falta (só você pode fazer)

Marque conforme for fazendo:

- [x] **Sua oferta.** Preenchida: Studio Lumes, site completo por R$ 3.000
      e site de uma página por R$ 2.000, 15 dias, 3 meses de manutenção
      grátis, e os exemplos do portfólio.
- [x] **Cidade.** Salvador, BA.
- [x] **Dados da empresa para a LGPD.** Razão social, CNPJ e endereço
      (da Receita Federal) estão em `postal_address`.
- [x] **E-mail de envio.** Você escolheu usar o domínio principal,
      `iagogomes@studiolumes.com.br`. Para proteger o e-mail do Studio, a
      configuração envia no máximo 20 por dia, começa com 5 e sobe 2 por
      dia, e para tudo se mais de 3% dos e-mails voltarem. Se as respostas
      de clientes começarem a cair em spam, pare e crie um domínio só para
      a prospecção.
- [x] **SPF, DKIM e DMARC** configurados no `studiolumes.com.br` (conferido
      na Hostinger em 11/12/2026: SPF com `_spf.mail.hostinger.com`, as três
      chaves DKIM `hostingermail-a/b/c`, DMARC `p=none` e MX da Hostinger).
      A caixa `iagogomes@` foi criada nesse mesmo dia, então é nova: a rampa
      de aquecimento (5 e-mails no 1º dia, +2 por dia) é importante.
- [ ] **Data do primeiro envio.** No dia em que ligar o envio, coloque a data
      em `warmup.start_date` (formato AAAA-MM-DD), para a rampa começar
      devagar.
- [ ] **Conta no DataForSEO** (dataforseo.com), para buscar no Google Maps.
      Custa centavos por busca; uma cidade inteira sai por menos de US$ 1.
      Sem ela, dá para testar com o OpenStreetMap, que é grátis mas tem
      poucas clínicas cadastradas no Brasil.
- [ ] **Assinatura do Claude** (Pro ou Max) e o Claude Code instalado.
- [ ] **Um computador ou servidor ligado** enquanto o agente trabalha.

## Passo a passo

### 1. Instalar
Num terminal (Mac ou Linux), dentro desta pasta:

```bash
bash instalar.sh
```

Isso baixa o sellbird em `~/sellbird`, aplica as correções e copia a
configuração. Depois, sempre entre na pasta e ative o ambiente:

```bash
cd ~/sellbird && source .venv/bin/activate
```

### 2. Preencher a configuração
Abra `~/sellbird/sellbird.local.yaml`, `~/sellbird/skills/product_knowledge.md`
e `~/sellbird/skills/email_rules.md` e troque tudo que diz `PREENCHER`.

### 3. Senha do e-mail e chave do DataForSEO
O instalador já criou o arquivo `~/sellbird/.env` com os dados da Hostinger
(`smtp.hostinger.com`, porta 465, e `imap.hostinger.com`, porta 993). Abra
esse arquivo num editor de texto e preencha:

- `SMTP_PASSWORD=` e `IMAP_PASSWORD=`: a senha do `iagogomes@studiolumes.com.br`.
- `DATAFORSEO_LOGIN=` e `DATAFORSEO_PASSWORD=`: o login da sua conta no
  DataForSEO.

Esse arquivo fica só no seu computador. Nunca mande a senha por chat ou
e-mail para ninguém.

Os e-mails que o sellbird envia por SMTP não aparecem na pasta "Enviados"
do seu webmail; o histórico fica no painel do sellbird (`sellbird dashboard`).
As respostas chegam normalmente na sua caixa de entrada.

### 4. Ligar os sinais que importam

```bash
sellbird signals --confirm NO_WEBSITE,UNCLAIMED_LISTING,REVIEW_RATING,REVIEW_COUNT,MAPS_RANK,IN_LOCAL_PACK,FOUND_IN_SERP,NO_ONLINE_BOOKING,SITE_PAGE_COUNT,BLOG_STALE,NO_SCHEMA_MARKUP,TECH_STACK,CONTACT_FOUND,DECISION_MAKER_TITLE,LIKELY_OWNER,EMAIL_PATTERN,EMAIL_STATUS,CONTACT_FORM_URL
```

### 5. Primeira busca, só para ver
Primeiro veja quanto vai custar, sem gastar nada:

```bash
sellbird discover --provider dataforseo_maps --estimate
```

Depois rode de verdade, com limite de US$ 2:

```bash
sellbird discover --provider dataforseo_maps --max-spend 2
```

Veja o resultado numa planilha:

```bash
sellbird companies
```

### 6. Lista de WhatsApp

```bash
python whatsapp_lista.py --assinatura "Iago, Studio Lumes"
```

Abra `whatsapp_clinicas.csv` no Excel ou no Google Planilhas. As clínicas sem
site vêm primeiro. Clique no link da coluna `link_whatsapp`, confira a
mensagem e envie. Marque a coluna `enviado`.

Cada clínica aparece uma vez só; para ver todas de novo, use `--todas`. Para
pegar só celulares, use `--so-celular` (telefone fixo pode não ter
WhatsApp).

### 7. E-mails
Ligue o agente:

```bash
sellbird run
```

Abra o painel para revisar e aprovar os e-mails antes de saírem:

```bash
sellbird dashboard
```

Nas primeiras semanas, leia todos os e-mails antes de aprovar.

## Cuidados importantes

- **WhatsApp bane números** que mandam muita mensagem para quem não
  conhece. Envie poucas por dia (comece com 10 a 20), personalize, e use um
  número de WhatsApp Business separado do seu pessoal. Se a pessoa pedir
  para parar, pare e anote.
- **LGPD:** o contato com empresas para oferecer um serviço profissional é
  permitido com base no legítimo interesse, desde que você diga quem é, use
  só dados públicos da empresa e pare quando pedirem. O sellbird já faz a
  parte do e-mail; no WhatsApp, quem controla é você.
- **CFM, CFO e CFN:** o site que você entregar precisa seguir as regras de
  publicidade de cada conselho. Os e-mails já evitam prometer pacientes ou
  resultados.
- **Hospitais** compram de outro jeito: decisão demorada, várias pessoas,
  às vezes licitação. Trate como uma venda maior, à parte.

## Rodar os testes

```bash
~/sellbird/.venv/bin/python -m pytest -q tests
```
