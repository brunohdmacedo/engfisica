# EngFísica Brasil

Aplicativo **100% offline-ready** para **Windows 11**, **macOS**, **Linux**, **iPhone (iOS)** e **Android** para acompanhamento curricular, ementas, bibliografias, diagrama dinâmico de pré-requisitos, **Pomodoro com registro de tempo de estudos**, Quadros de Optativas e vinculação com o **Google Agenda** para todos os cursos de **Engenharia Física** das universidades públicas do Brasil.

---

## Funcionalidades Principais

- **11 Universidades Públicas do Brasil (10 períodos):** UFSCar, USP · EEL, UNICAMP, UFRGS, UNILA (matriz oficial `MatrizEngenhariaFsica.pdf` + correquisitos e 5 Quadros de Optativas), UFLA, UFVJM, UFG, UFMS, UEMS e UFOPA, além de comparador lado a lado.
- **Hierarquia por Período & Pré-requisitos:** controle de disciplinas *Concluídas*, *Cursando*, *Disponíveis* e *Bloqueadas*, atualização em lote por período e optativas personalizadas.
- **Diagrama Dinâmico Interativo:** grafo SVG + HTML com pan, zoom, busca em destaque, foco em cadeia anterior/futura (*upstream*/*downstream*) e **Caminho Crítico**.
- **Ementa, Livros, Cronograma e Horários:** checklist de tópicos estudados, bibliografia básica e complementar, plano semestral de 16 semanas e sugestão automática de horários livres sem conflito com as aulas.
- **Limpeza & Atualização de Horários por Período:** ao mudar o período atual, conclui períodos anteriores, remove automaticamente horários de disciplinas já cursadas e gera a nova grade do período escolhido.
- **Pomodoro & Registro de Estudos:** cronômetro integrado às disciplinas (perfis 25/5/15, 50/10/20, 15/3/10 ou personalizado), alerta sonoro offline via Web Audio, mini-barra flutuante ao navegar entre telas, registro automático/manual de sessões em SQLite/`localStorage` e estatísticas por disciplina.
- **Mapa Interativo do Brasil (`#mapa`):** mapa vetorial 100% offline dos 27 estados com zoom suave nas cidades universitárias, galeria de fotos reais / logos oficiais dos campi e links oficiais de curso e ingresso.
- **Mapa Mundi de Engenharia Física (`#mundo`):** 26 universidades de referência em 20 países e 6 continentes (15 graduações de denominação oficial exata e 11 equivalentes auditadas com justificativa), zoom automático por região, guia passo a passo de ingresso e fotos/logos offline.
- **Dados, Egressos & Demografia (`#dados`):** painel interativo com vagas anuais, ativos, egressos acumulados, empresas/instituições de atuação (100% anônimo), gráficos de pizza e barras de gênero, cor/raça e tipo de ingresso por curso e universidade.
- **Rodapé, Créditos, Datalog, Privacidade & Termos:** rodapé completo e menus responsivos unificados (desktop e gaveta mobile `☰ Menu`) em todas as páginas (`index.html`, `novidades.html`, `privacidade.html` e `termos.html`), alimentados por `web/data/changelog.json` (**Bruno H. D. Macedo · Capivatech · AGPL-3.0**).
- **Funciona 100% Offline + Backup `.json` entre Aparelhos:** Service Worker (`web/sw.js`) + Manifest PWA (`web/manifest.json`) + armazenamento local no navegador (`localStorage`) ou banco SQLite local no PC, com exportação/importação de backup `.json` (incluindo histórico do Pomodoro) na aba **Perfil & Segurança**.
- **Login Seguro com Google (OAuth 2.0 + PKCE `S256`) + Google Agenda (quando online):** cookies `HttpOnly`, proteção CSRF (`X-CSRF-Token`), tokens criptografados no servidor, sincronização direta com Google Calendar API v3 e exportação `.ics` (RFC 5545) inclusive offline.

---

## Como Instalar e Usar Offline em Cada Dispositivo

### 1. 🪟 Windows 11 (Offline Nativo `.exe`)
- **Baixando pronto:** em [GitHub Releases](https://github.com/brunohdmacedo/engfisica/releases/latest) baixe **`EngFisicaBrasil-<versão>-Windows-x64.zip`**, extraia e dê um duplo clique em **`EngFisicaBrasil.exe`** (o `LEIA-ME.txt` do zip traz o passo a passo). Se o Windows bloquear o arquivo baixado: botão direito no `.zip` → *Propriedades* → **Desbloquear**; se o SmartScreen avisar: *Mais informações* → *Executar assim mesmo*.
- **Compilando no próprio Windows 11:** execute `scripts\build_windows.bat` (gera `dist\EngFisicaBrasil.exe`).
- Os dados ficam salvos localmente em `%APPDATA%\EngFisicaBrasil\engfisica.db` — não precisa de internet.

### 2. 🍏 macOS (Offline Nativo `.app` / `.dmg` / `.command`)
- **Uso imediato sem instalar nada:** dê um duplo clique em **`Abrir_EngFisica_macOS.command`** na raiz do projeto (inicia o servidor local com Python 3 e abre no navegador, 100% offline).
- **Baixando pronto:** em [GitHub Releases](https://github.com/brunohdmacedo/engfisica/releases/latest) baixe **`EngFisicaBrasil-<versão>-macOS.dmg`**, abra e **arraste o `EngFisicaBrasil` para a pasta Aplicativos** (o `.dmg` já traz o atalho e um `LEIA-ME.txt`). O app é assinado de forma *ad-hoc* (gratuita) e conferido pelo CI; o `.zip` é feito com `ditto`, que não quebra a assinatura.
- **Gerar `.app` e `.dmg` nativos:** execute `./scripts/build_macos.sh` no macOS.
- **⚠️ Aviso de assinatura (Gatekeeper) no macOS:** como o aplicativo é open-source e gratuito (sem certificado pago Apple Developer), o macOS pode exibir *"está danificado"* ou *"desenvolvedor não verificado"*. Arraste **`EngFisicaBrasil.app`** para `/Applications` e execute no **Terminal**:
  ```bash
  xattr -cr /Applications/EngFisicaBrasil.app
  ```
- **Via PWA no Safari / Chrome / Edge:** com o app aberto, instale pelo menu *Arquivo → Adicionar ao Dock* (Safari) ou ícone **⊕ Instalar** (Chrome/Edge).

### 3. 🐧 Linux (Offline Nativo Binário / `.deb` / `.tar.gz` / `.sh`)
- **Uso imediato sem compilar:** execute `./Abrir_EngFisica_Linux.sh` na raiz do projeto.
- **Baixando pronto:** em [GitHub Releases](https://github.com/brunohdmacedo/engfisica/releases/latest) baixe **`EngFisicaBrasil-<versão>-Linux-x64.deb`** (`sudo dpkg -i arquivo.deb`) ou **`.tar.gz`** (com atalho `.desktop`).
- **Gerar pacotes nativos:** execute `./scripts/build_linux.sh` (gera `dist/EngFisicaBrasil`, o `.tar.gz` e o `.deb`).
- Os dados ficam salvos localmente em `~/.engfisica-brasil/engfisica.db`.

### 4. 🤖 Android (App Nativo `.apk` + PWA Offline)
- **APK Nativo (recomendado):** baixe **`EngFisicaBrasil-<versão>-Android.apk`** em [GitHub Releases](https://github.com/brunohdmacedo/engfisica/releases/latest) e toque para instalar (ativando *Instalar apps desconhecidos*), ou compile localmente com `./scripts/build_android.sh`.
- **PWA pelo navegador:** abra `https://brunohdmacedo.tech/engfisica/` no **Chrome/Edge** → menu **⋮ → Instalar aplicativo**.

### 5. 🍎 iPhone / iPad (iOS — PWA 1 Toque + `.ipa` / Xcode Nativo)
- **Mais rápido (1 toque, sem computador):** abra `https://brunohdmacedo.tech/engfisica/` no **Safari** → **Compartilhar (□↑)** → **Adicionar à Tela de Início** → funciona 100% offline.
- **Pacote Nativo iOS (Capacitor):** baixe **`EngFisicaBrasil-<versão>-iOS-unsigned.ipa`** (para AltStore / Sideloadly / TrollStore) ou **`EngFisicaBrasil-<versão>-iOS-Xcode.zip`** em [GitHub Releases](https://github.com/brunohdmacedo/engfisica/releases/latest), ou compile no macOS com `./scripts/build_ios.sh`.

### 🔄 Transferir Dados entre PC e Celular (Offline)
Em **Perfil & Segurança → App Offline & Backup entre Dispositivos**, clique em **⬇️ Exportar Backup (.json)** em um aparelho e **⬆️ Importar Backup (.json)** no outro (via AirDrop, cabo USB, WhatsApp, etc.).

### 🔔 Aviso de nova versão

Um indicador fica no **canto inferior esquerdo** do aplicativo: **verde** com a versão instalada (`v1.18 · atualizado`) ou **vermelho** com a versão nova (`v1.18 → nova versão v1.19 · baixar`); o botão **↻** confere de novo. Quando a versão instalada não é a mais nova, um **pop-up** também avisa (uma vez por versão e sessão).

- A verificação roda **nos aplicativos de computador** (servidor local) e consulta o último Release no GitHub pela rota `/api/update`; clicar abre o download. Sem internet, o indicador só mostra a versão instalada.
- Na **web/PWA** o site já é sempre a versão mais nova: o indicador mostra só a versão.

---

## Como Enviar para o GitHub e Gerar os Executáveis (Windows, macOS, Linux e Web)

Repositório oficial: **[github.com/brunohdmacedo/engfisica](https://github.com/brunohdmacedo/engfisica)**  
Site Web/PWA (GitHub Pages): **[brunohdmacedo.github.io/engfisica](https://brunohdmacedo.github.io/engfisica/)**

```bash
git remote add origin https://github.com/brunohdmacedo/engfisica.git
git branch -M main
git push -u origin main
```

A versão publicada é a **primeira entrada de `web/data/changelog.json`**. A cada envio para a `main`, o workflow `.github/workflows/build-desktop.yml` roda os testes, compila Windows, macOS, Linux, Android e iOS e cria (ou atualiza) o Release dessa versão com `EngFisicaBrasil.exe` (zip), `.dmg`/`.zip` (macOS), `.tar.gz`/`.deb` (Linux), `.apk` e `.ipa`. Para uma versão nova: acrescente a entrada no `changelog.json`, troque o nome do cache em `web/sw.js` e envie para a `main`.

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

---

## Créditos, Datalog & Sobre o Autor

- **Autor:** [Bruno H. D. Macedo](https://brunohdmacedo.tech/) — Engenharia Física e mestrado em Física Aplicada · PPGFISA · UNILA · Foz do Iguaçu, Brasil
- **Organização:** [Capivatech](https://capivatech.github.io/) · Código livre sob **AGPL-3.0** · Sem telemetria
- **Datalog / Novidades:** `web/novidades.html` alimentado por `web/data/changelog.json`
