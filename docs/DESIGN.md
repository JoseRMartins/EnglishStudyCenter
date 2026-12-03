# Design da interface — tema arcade adaptado para a web

Vale para toda tela, template e CSS do projeto. Adaptado dos Núcleos 2 (Formatação e Estilo), 3 (Imagens) e 4 (Texto, Marcadores e Tabelas) do usuário, escritos originalmente para aulas no Google Docs. O que é específico do Docs (A4, paginação, sumário com número de página, capa escura, marcadores `§`, ficha da aula) não se aplica aqui.

## 1. Ideia geral

Visual de jogo de celular para aprender: leve, arredondado, colorido em pastel, com sensação de fase vencida. A web permite o que o Docs não permitia: cantos arredondados de verdade, o efeito "apertável" animado e ícones em SVG.

- Tudo original. Nenhum logotipo, mascote, personagem ou elemento de marca de terceiros (Wizard, Wiz.me, Catch Up, Anki ou qualquer outro), nem como inspiração visível.
- Material de estudo para adulto: enfeite nunca atrapalha a leitura de um exercício, de uma frase ou de um controle de áudio.
- Proporção de cor na tela: cerca de 60% branco, 30% pastel, 10% cor forte.
- 100% offline: fontes, ícones e imagens servidos de `app/static/`. Proibido CDN, Google Fonts remoto, framework CSS e imagem externa.

## 2. Tokens (`:root` em `app/static/css/app.css`)

### 2.1 Fontes

| Token | Valor |
|---|---|
| `--font-text` | Fredoka (títulos, texto, botões) |
| `--font-mono` | Roboto Mono (texto literal: frase-modelo, fonemas, comando) |

Baixar uma vez do repositório oficial `google/fonts` no GitHub, com o arquivo de licença de cada família, para `app/static/fonts/`. Usar `@font-face` local (variável `.ttf` ou convertida para `.woff2`), `font-display: swap`, fallback `system-ui, sans-serif`. Registrar origem, versão e SHA-256 no STATUS.

| Uso | Tamanho | Peso |
|---|---|---|
| Corpo | 16 px, entrelinha 1,55 | 400 |
| Título da página (h1) | 28 px | 700 |
| Título de seção (h2) | 22 px | 600 |
| Título 3 (h3) | 18 px | 600, tom escuro da cor do módulo |
| Texto secundário, legenda | 13–14 px | 400–500 |
| Pílula | 11 px, maiúsculas, espaçamento 0,06 em | 700 |
| Texto literal | Roboto Mono 15 px | 400 |

Títulos em caixa normal. Maiúsculas só nas pílulas.

### 2.2 Paleta de seis cores (pastel / forte / escuro)

| Nº | Nome | Pastel (fundos) | Forte (bordas, ícones, barras) | Escuro (texto sobre pastel) |
|---|---|---|---|---|
| 1 | Menta | `#D7F5E3` | `#3DBE7A` | `#1E6B45` |
| 2 | Céu | `#DCEBFF` | `#4A90E2` | `#1F4F8A` |
| 3 | Manteiga | `#FFF4C7` | `#F2B705` | `#7A5A00` |
| 4 | Pêssego | `#FFE2D1` | `#F28B5B` | `#8A3E18` |
| 5 | Lilás | `#ECE3FF` | `#8E6CEF` | `#4B2F9E` |
| 6 | Rosa | `#FFE0EC` | `#E8618C` | `#8A2449` |

### 2.3 Neutros

| Token | Valor | Uso |
|---|---|---|
| `--ink` | `#3A3550` | Texto |
| `--muted` | `#9A93AD` | Texto secundário, rótulos |
| `--line` | `#E6E4EE` | Bordas neutras, divisórias |
| `--bg-soft` | `#F6F5FA` | Fundo da área principal, bloco literal |
| `--surface` | `#FFFFFF` | Cabeçalho, barra lateral, cartões neutros |

### 2.4 Cor fixa de cada módulo

A cor identifica o módulo em todas as telas dele: cartão da home, cabeçalho da área, pílulas, barras de progresso, botões principais.

| Módulo | Cor | Por quê |
|---|---|---|
| Guided Audio | Céu | Som, calma, foco auditivo |
| Interactive Practice | Lilás | Atividade variada |
| Flashcards | Rosa | Repetição rápida |
| Grammar Lab | Manteiga | Estrutura, regra |

**Menta e Pêssego ficam reservadas** e nunca são cor de módulo: menta = **concluído e certo** (blocos feitos, contador de feitas, resposta correta); pêssego = erro e aviso.

### 2.5 Regras de contraste

- Sobre pastel, texto no tom escuro da mesma cor. Texto branco só sobre cor forte.
- Cor nunca é o único sinal: todo estado tem ícone ou emoji e texto ("✓ Correto", "✗ Tente de novo").
- Foco visível em todo elemento interativo: contorno de 3 px na cor forte do módulo (ou `--ink` na home), afastado 3 px.

### 2.6 Cor de ação (o que fazer agora)

| Token | Valor | Uso |
|---|---|---|
| `--acao` | `#D63B3B` (vermelho) | Só o verbo da tarefa atual, em negrito: "Ouça e repita:", "Diga em inglês:", "Transforme:". Nada mais usa esse vermelho. |

Pedido do usuário (02/12/2026): a instrução precisa saltar aos olhos. O vermelho não colide com erro, porque erro é pêssego (laranja).

## 3. Componentes

### 3.1 Cartão apertável
O componente base de toda superfície clicável ou de destaque.
- Fundo branco ou pastel, borda de 2 px na cor forte, **borda inferior de 5 px** na mesma cor, raio de 18 px, recuo interno de 20–24 px.
- Clicável: `:hover` sobe 2 px; `:active` desce 3 px e a borda inferior cai para 2 px (efeito de botão de jogo). Transição de 120 ms. Com `prefers-reduced-motion`, sem deslocamento.

### 3.2 Pílula
Texto curto em maiúsculas, fundo na cor forte, texto branco, raio total, recuo 3 × 10 px. Ex.: `ÁUDIO GUIADO`, `3 PACOTES`. Variante suave: fundo pastel, texto escuro.

### 3.3 Adesivo (ícone)
Círculo na cor forte, contorno branco de 3 px, sombra suave embaixo (`0 3px 0 rgba(58,53,80,.18)`), ícone branco ocupando cerca de 45% do diâmetro. Tamanhos: 56 px em cartão de módulo, 40 px em lista, 24 px em linha de texto.
- Ícones: Font Awesome Free, estilo sólido, SVGs copiados do repositório oficial para `app/static/icons/` (só os usados), servidos como sprite ou inline. Crédito "Ícones: Font Awesome Free, CC BY 4.0" no rodapé.
- Mesmo assunto, mesmo ícone, em todas as telas.

| Uso | Ícone FA |
|---|---|
| Home | `house` |
| Guided Audio | `headphones` |
| Interactive Practice | `puzzle-piece` |
| Flashcards | `layer-group` |
| Grammar Lab | `flask` |

### 3.4 Quadros de destaque
Cartão apertável não clicável, fundo pastel. Primeira linha: emoji + nome, 16 px negrito, tom escuro.

| Quadro | Emoji | Cor |
|---|---|---|
| Conceito-chave | 💡 | Manteiga |
| Regra | 🧩 | Céu |
| Observação | 📌 | Lilás |
| Atenção | ⚠️ | Pêssego |
| Resumo | 🌟 | Menta |

### 3.5 Retorno certo × errado
- **Certo:** fundo menta pastel, borda menta forte, ✓ em adesivo menta, texto menta escuro.
- **Errado:** fundo pêssego pastel, borda pêssego forte, ✗ em adesivo pêssego, resposta dada riscada, resposta correta logo abaixo em menta.
- **Motivo:** linha branca com 💡 e a explicação.

### 3.6 Bloco literal
Frase-modelo, fonemas, texto para copiar. Fundo `--bg-soft`, borda esquerda de 4 px na cor forte do módulo, raio 10 px, Roboto Mono 15 px. Texto sempre selecionável, nunca imagem.

### 3.7 Progresso, contadores e celebrações
Sessões divididas em blocos (aulas do Guided Audio) usam o **mapa de blocos** do padrão 11A-4 (seção 4.1): um nó por bloco ligado por uma linha. Bloco concluído = nó menta com ✓ e linha menta até ele; bloco atual = nó branco com borda e halo na cor do módulo, nome em negrito; blocos futuros = nó branco numerado, borda `--line`. Dentro do bloco atual, pontinhos de faixa ("faixa 1 de 3 do bloco"). Sessões sem blocos usam a barra segmentada: um segmento por item, concluído em menta, atual pulsando, restante `--line`.

**Contadores em pílula:** "✓ 8 feitas" (menta), "⏱ faltam 13" (manteiga) e "de 21 faixas" em texto secundário.

**Animação em toda barra e todo número de progresso:**
- Números (feitas, faltam, faixa X de Y, porcentagens) contam até o valor novo em 400–600 ms, com um pequeno pulo de escala (1 → 1,15 → 1) ao mudar.
- Barras e linhas crescem com transição de largura de 500 ms, `ease-out`.
- Nó que vira concluído: troca de cor com "pop" (0,8 → 1,15 → 1) e o ✓ se desenhando.
- Halo do nó atual e pontinho da faixa atual pulsam devagar.
- Ao carregar a página, as barras partem de zero até o valor salvo, uma vez só.

Celebrações no estilo de jogo, curtas (menos de 1 s) e sem bloquear o áudio nem a interação:
- **Item concluído:** o segmento enche com um pequeno salto, um adesivo ✓ aparece e some, e uma explosão curta de estrelas ou confete sai do segmento.
- **Bloco concluído:** pílula "Bloco concluído" com animação de entrada.
- **Sessão concluída:** tela de vitória no próprio cartão, com troféu animado, confete, total de itens e tempo estudado, e botão para voltar.

Só CSS e JS puros, sem biblioteca e sem som de efeito. Com `prefers-reduced-motion`: sem movimento, só a troca de cor. O progresso da sessão fica salvo no SQLite: reabrir retoma do último item, com a opção "Recomeçar".

### 3.8 Botões
Primário: cartão apertável compacto, fundo cor forte, texto branco, 16 px 600, altura mínima 44 px. Secundário: fundo branco, borda forte, texto escuro.

### 3.9 Estados da atividade (cor com função)
Cor codifica o que o aluno deve fazer, nunca enfeita. Cada estado tem cor, ícone e texto, e a mesma cor vale em todos os módulos:

| Estado | Cor | Exemplo de rótulo |
|---|---|---|
| Ouça / leia (estímulo em andamento) | cor do módulo | 🎧 Ouça |
| Sua vez (aluno produz) | Manteiga, com contagem regressiva visual | 🗣️ Sua vez: fale agora |
| Confira (resposta-modelo, acerto) | Menta | ✅ Confira |
| Erro, aviso | Pêssego | ✗ Tente de novo |
| Pausado, inativo | neutros | ⏸ Pausado |

Idioma do texto exibido: pílula `EN` na cor do estado para inglês (texto principal, maior); pílula `PT` em tom secundário para português (texto menor, cor `--muted`).

**Orçamento de cor:** no máximo 3 cores da paleta visíveis ao mesmo tempo dentro de um cartão, além dos neutros. Mais que isso polui; menos que isso (tudo preto ou tudo azul) esconde a hierarquia.

## 4. Estrutura da tela (shell)

Toda página usa `base.html` com três regiões:

1. **Barra lateral esquerda** (largura 96 px, fundo branco, borda direita `--line`): itens empilhados, cada um com adesivo de 40 px e rótulo de 12 px embaixo. Item ativo: fundo pastel neutro (`--bg-soft`), barra vertical de 4 px à direita na cor forte e rótulo em negrito. **Por decisão do usuário, hoje só existe o item Home.** Novos itens só a pedido dele.
2. **Cabeçalho** (altura 64 px, fundo branco, borda inferior `--line`): título `English Study Center` em Fredoka 22 px 700, cor `--ink`. Nada mais por enquanto.
3. **Área principal**: fundo `--bg-soft`, conteúdo centralizado com largura máxima de 1120 px e margem de 32 px.

**Telas de estudo** (aula, exercício, cartão): seguem o padrão 11A-4 (seção 4.1): cabeçalho da aula, cartão de progresso, palco sem cartão e player ou controles fixos embaixo, na largura da área principal. Sem painéis laterais de objetivos ou roteiro: a navegação é pelo mapa de blocos (ou pela barra segmentada, em sessões sem blocos, 3.7).

Barra lateral e cabeçalho ficam fixos ao rolar. Uso só no PC: projetar para 1280–1920 px de largura; abaixo de 900 px os cartões viram uma coluna.

### 4.1 Padrão de tela de estudo "11A-4" (aprovado pelo usuário em 02/12/2026)

Referência visual: `docs/mockups/guided-audio-11A4.png`. Estrutura, de cima para baixo:

1. **Cabeçalho da aula:** adesivo do módulo, título e linha de dados (lições, faixas, duração). À direita, o **interruptor de modo**: cápsula branca apertável com duas opções; a ativa preenchida na cor do módulo com texto branco e ícone, a inativa em texto secundário.
2. **Cartão "Blocos da aula":** rótulo, contadores em pílula à direita (3.7) e o mapa de blocos.
3. **Palco** (sem cartão, fundo da página): pontinhos de faixa do bloco, pílula de estado (3.9), frase grande centralizada com transcrição sincronizada e o significado em PT menor abaixo, quando houver.
4. **Player fixo embaixo** (cartão apertável de largura total): à esquerda, adesivo na cor do estado + rótulo da faixa (ver GUIDED_AUDIO.md, "Rótulo da faixa") + "Faixa 9 de 21 · Bloco 4 de 9"; no centro, anterior, **pausar/tocar grande na cor do módulo**, próxima e repetir (borda menta); à direita, Velocidade (chips na cor do módulo), Resposta (chips manteiga) e a caixa Texto.

O mesmo esqueleto vale para as telas de estudo dos outros módulos, trocando o conteúdo do palco.

## 5. Imagens

- Ilustrações **criadas por código** (SVG escrito à mão no projeto), em `app/static/img/`. Nenhuma imagem baixada da internet, nenhuma foto de pessoa, nenhuma marca.
- Cada ilustração usa só a cor do módulo (pastel no preenchimento, forte em contornos, escuro em detalhes) mais os neutros. Formas arredondadas, traço grosso (3–4 px), sem degradê, sem 3D, sem sombra realista.
- Toda imagem tem `alt` descritivo, ou `alt=""` quando for decorativa e o texto ao lado já disser tudo.

## 6. Texto na interface

Herdado do Núcleo 4, na medida da web:
- Explicação (teoria do Grammar Lab, motivo de um erro, instrução de exercício) vem em frases completas. Lista só para organizar itens paralelos, 3 a 7 itens, sem subníveis.
- Título diz o assunto ("Simple Past × Present Perfect"), nunca rótulo genérico ("Introdução", "Exemplo:", "Prática").
- Um emoji por título no máximo, coerente com o assunto. Emoji nunca entra em bloco literal, frase-modelo ou resposta.
- Interface em português do Brasil; conteúdo de estudo em inglês.

## 7. Conferência antes de entregar qualquer tela

1. Abrir no navegador com a rede desligada: fontes, ícones e imagens carregam.
2. Nenhuma requisição a endereço fora de `127.0.0.1` (conferir na aba Rede).
3. Contraste: texto escuro sobre pastel, branco só sobre forte.
4. Navegação completa por teclado, com foco visível.
5. Cores de módulo conforme 2.4; menta e pêssego só em retorno e aviso.
6. Console do navegador sem erros.
7. Captura de tela da página entregue ao usuário para aprovação visual.
