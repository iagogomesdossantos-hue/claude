# Claude skills

Skills do Claude Code instaladas a partir de [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills).

Para atualizar:

```bash
npx skills add coreyhaines31/marketingskills --skill '*' --agent claude-code -y
```

## Plugins

O `.claude/settings.json` registra o marketplace `heygen-com/hyperframes` e ativa o plugin `hyperframes@hyperframes` (HyperFrames da HeyGen: HTML → vídeo).

## Design sem cara de IA

Fluxo do guia "5 ferramentas de design" (Deploy Club):

1. **Gosto**: `design-taste-frontend` ([Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill), MIT, v2.5.1). Copiada de `skills/taste-skill` do repositório depois de revisar o `SKILL.md` e os scripts. Ela declara um hook `Stop` que roda `scripts/gate.mjs` só quando existe um build ativo (`.taste-skill/build.json`). Precisa de Node 22+ e Chrome/Chromium.
2. **Referência**: um `DESIGN.md` de [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md), copiado para a raiz de cada projeto (não fica aqui).
3. **Imagem vira código**: na v2.5 a Taste Skill virou uma skill só, sem a `image-to-code` separada. Mande a imagem de referência e peça para implementar seção por seção.
4. **Auditoria**: `web-design-guidelines` (vercel-labs/agent-skills).
5. **Conferência**: Playwright ([microsoft/playwright-cli](https://github.com/microsoft/playwright-cli)), não instalado aqui. Nas sessões na nuvem o Playwright já vem instalado.

Para atualizar a Taste Skill:

```bash
npx skills add https://github.com/Leonxlnx/taste-skill --skill design-taste-frontend --agent claude-code -y
```
