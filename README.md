# EngFísica Brasil

Aplicativo **100% offline-ready** para **Windows 11**, **macOS**, **iPhone (iOS)** e **Android** para acompanhamento curricular, ementas, bibliografias, diagrama dinâmico de pré-requisitos, planejamento de estudos, Quadros de Optativas e vinculação com o **Google Agenda** para todos os cursos de **Engenharia Física** das universidades públicas do Brasil.

---

## Funcionalidades Principais

- **11 Universidades Públicas do Brasil (10 períodos):** UFSCar, USP · EEL, UNICAMP, UFRGS, UNILA (matriz oficial `MatrizEngenhariaFsica.pdf` + correquisitos e 5 Quadros de Optativas), UFLA, UFVJM, UFG, UFMS, UEMS e UFOPA, além de comparador lado a lado.
- **Hierarquia por Período & Pré-requisitos:** controle de disciplinas *Concluídas*, *Cursando*, *Disponíveis* e *Bloqueadas*, atualização em lote por período e optativas personalizadas.
- **Diagrama Dinâmico Interativo:** grafo SVG + HTML com pan, zoom, busca em destaque, foco em cadeia anterior/futura (*upstream*/*downstream*) e **Caminho Crítico**.
- **Ementa, Livros, Cronograma e Horários:** checklist de tópicos estudados, bibliografia básica e complementar, plano semestral de 16 semanas e sugestão automática de horários livres sem conflito com as aulas.
- **Limpeza & Atualização de Horários por Período:** ao mudar o período atual, conclui períodos anteriores, remove automaticamente horários de disciplinas já cursadas e gera a nova grade do período escolhido.
- **Funciona 100% Offline + Backup `.json` entre Aparelhos:** Service Worker (`web/sw.js`) + Manifest PWA (`web/manifest.json`) + armazenamento local no navegador (`localStorage`) ou banco SQLite local no PC, com exportação/importação de backup `.json` na aba **Perfil & Segurança**.
- **Login Seguro com Google (OAuth 2.0 + PKCE `S256`) + Google Agenda (quando online):** cookies `HttpOnly`, proteção CSRF (`X-CSRF-Token`), tokens criptografados no servidor, sincronização direta com Google Calendar API v3 e exportação `.ics` (RFC 5545) inclusive offline.

---

## Como Instalar e Usar Offline em Cada Dispositivo

### 1. 🪟 Windows 11 (Offline Nativo `.exe`)
- **Baixando pronto (GitHub Actions):** após enviar para o GitHub, baixe o artefato **`EngFisicaBrasil-Windows-x64`** na aba **Actions** (ou em **Releases** se criar tag `v*`) e dê um duplo clique em **`EngFisicaBrasil.exe`**.
- **Compilando no próprio Windows 11:** execute `scripts\build_windows.bat` (gera `dist\EngFisicaBrasil.exe`).
- Os dados ficam salvos localmente em `%APPDATA%\EngFisicaBrasil\engfisica.db` — não precisa de internet.

### 2. 🍏 macOS (Offline Nativo `.app` / `.dmg` / `.command`)
- **Uso imediato sem instalar nada:** dê um duplo clique em **`Abrir_EngFisica_macOS.command`** na raiz do projeto (inicia o servidor local com Python 3 e abre no navegador, 100% offline).
- **Gerar `.app` e `.dmg` nativos:** execute `./scripts/build_macos.sh` no macOS (ou baixe o artefato **`EngFisicaBrasil-macOS`** no GitHub Actions).
- **Via PWA no Safari / Chrome / Edge:** com o app aberto, instale pelo menu *Arquivo → Adicionar ao Dock* (Safari) ou ícone **⊕ Instalar** (Chrome/Edge).

### 3. 🍎 iPhone / iPad (iOS — 100% Offline como App na Tela de Início)
1. Publique o projeto no **GitHub Pages** (automático pelo workflow `.github/workflows/deploy-pages.yml` — funciona em HTTPS) ou acesse pelo Safari na rede local.
2. Abra o link no **Safari** (na primeira abertura com internet, o Service Worker salva todas as páginas, grades, ementas e diagramas no aparelho).
3. Toque no botão **Compartilhar (□↑)** → **Adicionar à Tela de Início** → **Adicionar**.
4. Depois disso, o ícone **EngFísica** abre em tela cheia e funciona **100% sem internet (modo avião)** salvando tudo no aparelho.

### 4. 🤖 Android (100% Offline como App Instalado)
1. Abra o link do GitHub Pages (ou servidor local) no **Chrome** ou **Edge**.
2. Toque em **📲 Instalar App Offline** (ou no menu **⋮ → Instalar aplicativo**).
3. O app é instalado no celular e passa a funcionar integralmente offline.

### 🔄 Transferir Dados entre PC e Celular (Offline)
Em **Perfil & Segurança → App Offline & Backup entre Dispositivos**, clique em **⬇️ Exportar Backup (.json)** em um aparelho e **⬆️ Importar Backup (.json)** no outro (via AirDrop, cabo USB, WhatsApp, etc.).

---

## Como Enviar para o GitHub e Gerar os Executáveis

```bash
git remote add origin https://github.com/SEU_USUARIO/engfisica-brasil.git
git branch -M main
git push -u origin main
```

Para gerar e anexar automaticamente `EngFisicaBrasil.exe` (Windows) e `EngFisicaBrasil-macOS.dmg` (macOS) em **Releases**:

```bash
git tag v1.0.0
git push origin v1.0.0
```

E para ativar o site PWA gratuito (para instalar no **iPhone** e **Android**): no GitHub vá em **Settings → Pages → Source: GitHub Actions**.

---

## Execução Manual em Desenvolvimento

```bash
python3 server.py --port 8765
```

Acesse **`http://127.0.0.1:8765`**.
Conta demo pré-populada: `demo@engfisica.br` / `engfisica2026`.

## Testes Automatizados

```bash
python3 -m unittest discover -s tests -v
python3 launcher.py --check
```
