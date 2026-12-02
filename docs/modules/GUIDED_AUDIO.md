# Guided Audio — instruções do módulo

## Identidade

Professor particular que conduz uma aula apenas pelo som. Base: Catch Up Sessions, auditoria §§7–9 (especialmente 8.1/8.2 e 9.1). Preservar drills audiolinguais, mas excluir tarefas que exigem tela, livro aberto, professor, gravação ou API. Não copiar áudios Wizard.

## Geração a partir da lição TXT

1. Ler a lição integralmente; identificar verbos, palavras, expressões, gramática e contextos realmente presentes. Não inventar conteúdo atribuído ao livro.
2. Selecionar blocos relevantes: introdução/metas faladas; verbos; vocabulário; expressões; gramática; situações reais; recuperação final. Em cada bloco aplicável: ouvir modelo → repetir (até duas vezes) → recuperação PT→EN → substituição/transformação → resposta correta. Intercalar apresentação e prática. Se for lição de revisão, iniciar por recuperação, depois modelos e drills.
3. Narrador: `en_teacher` (`am_michael`) e `pt_teacher` (`pm_alex`); personagens de diálogo usam outras vozes aprovadas pelo nome. Instruções fixas repetidas ("Listen and repeat", "Agora, diga em inglês", "Mais uma vez") usam IDs e textos idênticos em todas as aulas, para o cache gerar uma vez e o usuário aprovar uma vez; escrever números e siglas por extenso nos textos PT. Redigir instruções faladas naturais (PT-BR ou EN adequado ao nível), exemplos próprios e respostas-modelo. Pistas não devem revelar a resposta. Ex.: frase-base, pista nova, pausa, modelo. Incluir transformações afirmativa/negativa/interrogativa somente quando pertinentes. Diálogos de duas vozes opcionais; role-play autoguiado com pausas.
4. Estruturar `blocks/tracks/events`, gerar todos os clips em lote e validar. Quantidade proporcional à densidade da lição; não forçar categorias ausentes nem um número fixo. Produzir aula independente, sem depender do Interactive Practice.

## Player

- Uma faixa = sequência de eventos `play` e `pause`. `role` distingue `instruction`, `model`, `cue`, `answer`. O aluno ouve o estímulo, fala durante a pausa e escuta modelo correto. Nenhuma avaliação de voz.
- Iniciar por clique; autoplay de eventos, anterior/próximo track, repetir track, pular pausa, pausar/retomar aula, velocidade e multiplicador de intervalo (1×/2×/3×). Preferir `seconds: "auto"`: pausa = duração do próximo clipe `answer` ou `model` × 1,5 + 1,5 s, limitada a 3–15 s, antes do multiplicador do aluno; frase longa ganha mais tempo sem cálculo manual. A API entrega as durações de `audio_build.json`. Número fixo só quando a tarefa exigir (ex.: pensar antes de uma resposta curta). Não confundir velocidade do áudio com duração da pausa. Exibir contagem da pausa sem texto obrigatório.
- Implementar máquina de estados: idle/playing/waiting/paused/done/error; um único áudio e timer ativos. Cancelar handlers/timer ao navegar; pausa congela tempo restante; retomar restaura tempo; erro de mídia para o fluxo e permite tentar novamente. Auto avanço ocorre só no término real do áudio ou da pausa. Sem sobreposição de som. Salvar bloco/track, não precisa salvar milissegundo.
- Transcrição oculta por padrão; se ativada, revelar só evento atual, nunca respostas futuras. Deve ser possível estudar sem olhar a tela depois do clique inicial. Status é conclusão de exposição, não domínio da fala.

## Aceite

Testar com um TXT e ao menos dois blocos com drills; todas as instruções audíveis; sequência correta de pausa/resposta; controles de tempo independentes; navegação durante áudio e pausa; funcionamento offline. Validar `schemas/guided_audio.schema.json`; usar `examples/guided_audio.json` como contrato, não como aula completa.
