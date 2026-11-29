# Claude skills

Skills do Claude Code instaladas a partir de [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills).

Para atualizar:

```bash
npx skills add coreyhaines31/marketingskills --skill '*' --agent claude-code -y
```

## Plugins

O `.claude/settings.json` registra o marketplace `heygen-com/hyperframes` e ativa o plugin `hyperframes@hyperframes` (HyperFrames da HeyGen: HTML → vídeo).

## Skills de vídeo, Google Cloud e three.js

Instaladas com `npx skills add <repo> --skill '*' --agent claude-code -y` (registradas no `skills-lock.json`):

- `google/skills`: Google Cloud, Gemini, BigQuery, GKE etc.
- `iart-ai/tiktok-video-skills`: caption-animation, countdown-video, lower-thirds, short-form-video
- `cloudai-x/threejs-skills`: threejs-*

Copiadas à mão (não usam `skills add`):

- `ffmpeg-skill`: `npx ffmpeg-skill setup`
- `shorts`: de [AgriciDaniel/claude-shorts](https://github.com/AgriciDaniel/claude-shorts) (`install.sh`)
- `ghost-editor`: de [kurbaitaev/ghost-editor](https://github.com/kurbaitaev/ghost-editor) (arquivos versionados; sons, músicas e emoji vêm de `python3 .claude/skills/ghost-editor/scripts/library_restore.py`)

Dependências que não ficam no git (instalar em cada máquina/sessão):

```bash
pip install -U openai-whisper "yt-dlp[default]" opencv-python google-genai pillow numpy faster-whisper mediapipe
```

```bash
cd .claude/skills/shorts/remotion && npm install
```
