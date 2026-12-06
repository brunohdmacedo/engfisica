# EngFísica Brasil

Aplicativo web e desktop para acompanhamento curricular, ementas, bibliografias, diagrama dinâmico de pré-requisitos, planejamento de estudos e vinculação com o **Google Agenda** para todos os cursos de **Engenharia Física** das universidades públicas do Brasil.

---

## Funcionalidades Principais

- **11 Universidades Públicas do Brasil (10 períodos):** UFSCar, USP · EEL, UNICAMP, UFRGS, UNILA, UFLA, UFVJM, UFG, UFMS, UEMS e UFOPA, além de comparador lado a lado.
- **Hierarquia por Período & Pré-requisitos:** controle de disciplinas *Concluídas*, *Cursando*, *Disponíveis* e *Bloqueadas*, atualização em lote por período e cadastro de optativas personalizadas.
- **Diagrama Dinâmico Interativo:** grafo SVG + HTML com pan, zoom, busca em destaque, foco em cadeia anterior/futura (*upstream*/*downstream*) e **Caminho Crítico**.
- **Ementa, Livros, Cronograma e Horários:** checklist de tópicos estudados, bibliografia básica e complementar, plano semestral de 16 semanas e sugestão automática de horários livres sem conflito com as aulas.
- **Limpeza & Atualização de Horários por Período:** ao mudar o período atual, conclui períodos anteriores, remove automaticamente horários de disciplinas já cursadas e gera a nova grade do período escolhido.
- **Login Seguro com Google (OAuth 2.0 + PKCE `S256`) + Google Agenda:** cookies `HttpOnly`, proteção CSRF (`X-CSRF-Token`), tokens criptografados no servidor, sincronização direta com Google Calendar API v3, exportação `.ics` (RFC 5545) e links rápidos.

---

## 1. Como Enviar para o GitHub

O repositório já vem com `.gitignore`, workflows do GitHub Actions e `README.md`. Para publicar em um novo repositório seu no GitHub:

```bash
git remote add origin https://github.com/SEU_USUARIO/engfisica-brasil.git
git branch -M main
git push -u origin main
```

Para publicar também uma *Release* com o `.exe` anexado automaticamente:

```bash
git tag v1.0.0
git push origin v1.0.0
```

---

## 2. Como Gerar o `.exe` para Windows

### Opção A — Automático na Nuvem (GitHub Actions, sem precisar de Windows)
1. Ao enviar para o GitHub (`git push -u origin main`), o workflow [`.github/workflows/build-windows-exe.yml`](.github/workflows/build-windows-exe.yml) executa os testes no Linux e compila **`EngFisicaBrasil.exe`** em uma máquina `windows-latest` usando PyInstaller.
2. Abra a aba **Actions** do seu repositório no GitHub, clique na execução mais recente e baixe o artefato **`EngFisicaBrasil-Windows-x64`** (contendo `EngFisicaBrasil.exe` e `EngFisicaBrasil-Windows-x64.zip`).
3. Se você enviar uma tag `v*` (ex: `v1.0.0`), os arquivos também são anexados automaticamente em **Releases**.

### Opção B — Diretamente no Windows (Local)
No Windows (com Python 3.11+ instalado):

```bat
scripts\build_windows.bat
```

O executável será gerado em `dist\EngFisicaBrasil.exe`. Ao abrir, os dados do usuário ficam salvos de forma persistente em `%APPDATA%\EngFisicaBrasil\engfisica.db`.

---

## 3. Como Rodar Localmente via Python (macOS / Linux / Windows)

Não requer dependências externas (`npm` ou `pip`):

```bash
python3 server.py --port 8765
```

Acesse **`http://127.0.0.1:8765`**.
Para testar instantaneamente sem criar conta:
- **Conta Demo:** `demo@engfisica.br` / `engfisica2026`

### Configurar Login Google OAuth 2.0 (Opcional)
1. Acesse o [Google Cloud Console](https://console.cloud.google.com/apis/credentials), ative a **Google Calendar API** e crie um **ID do cliente OAuth (Aplicativo da Web)**.
2. Cadastre como URI de redirecionamento autorizado: `http://127.0.0.1:8765/api/auth/google/callback`.
3. Na tela inicial do app, clique em **⚙️ Configurar Google OAuth** para salvar as credenciais localmente com segurança (`data/oauth_config.json`, permissão `0600`), ou use variáveis de ambiente conforme [`.env.example`](.env.example).

---

## 4. Deploy Web Estático (GitHub Pages)

O workflow [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml) publica a pasta `web/` no GitHub Pages automaticamente (basta ativar *Settings → Pages → Source: GitHub Actions*). Em hospedagem estática, o app alterna automaticamente para persistência local via `localStorage` com exportação `.ics`.

---

## Testes Automatizados

```bash
python3 -m unittest discover -s tests -v
python3 launcher.py --check
```
