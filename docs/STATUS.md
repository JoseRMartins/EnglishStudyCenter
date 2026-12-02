# STATUS

## Etapa atual
Pré-etapa 0 concluída. Próximo passo: etapa 0 (ambiente), a pedido do usuário.

## Decisões tomadas antes da etapa 0 (02/12/2026)

| Tema | Decisão | Origem |
|---|---|---|
| Motor de voz | Kokoro-82M via `kokoro-onnx`, FP32 (`kokoro-v1.0.onnx` + `voices-v1.0.bin`, release `model-files-v1.0`) | Usuário comparou Kokoro, Piper e edge-tts por escuta; Kokoro venceu |
| G2P | Embutido do kokoro-onnx (espeak-ng), `en-us` e `pt-br`; sem misaki/spaCy | Teste do Claude |
| Vozes EN | `am_michael`, `am_fenrir`, `am_puck`, `am_echo`, `am_liam`, `am_eric`, `am_onyx`, `am_santa` | Aprovadas pelo usuário; `am_adam` reprovada |
| Voz PT | `pm_alex`; reserva `pm_santa` | Usuário aceita qualquer voz masculina PT |
| Narrador padrão | `en_teacher` = `am_michael`, `pt_teacher` = `pm_alex` | Proposta do Claude |
| Áudios da Wizard | Proibidos, mesmo com frases iguais | Usuário |
| Interface | 1 plataforma, 4 partes | Usuário |
| PC alvo | Windows 11, ~8 GB RAM, sem GPU | Usuário |
| Desenvolvimento | Aba Code do Claude Desktop, local | Usuário |
| Anki | Uso só no PC; importação do histórico na última etapa | Usuário |
| Agendamento de cartões | FSRS (`fsrs`) | Proposta do Claude, revisável |
| Uso | Só no PC; sem celular, sem exportação de aula em MP3 único | Usuário |

## Achados do teste de síntese

- `read` no passado sai como presente (/ɹˈiːd/) no espeak-ng. Correção comprovada com `pron: {"read": "ɹˈɛd"}` + `is_phonemes=True`. `live` e `record` saíram corretos pelo contexto.
- Frases de referência para o smoke test da etapa 0:
  - EN (`am_michael`): "Last Saturday, I went to the supermarket with my brother. We bought some bread, cheese and coffee. On the way home, it started to rain, so we stopped at a small café. I read the news on my phone while he talked to the waiter." (com `pron` para `read`)
  - PT (`pm_alex`): "No sábado passado, eu fui ao supermercado com o meu irmão. Agora, diga em inglês: eu fui ao banco ontem. Muito bem. Agora troque banco por escola e repita a frase inteira."


## Pendências do usuário
- Nenhuma. Fontes copiadas pelo Claude em 02/12/2026 a partir de `C:\Users\joser\OneDrive\40 Estudos\42 Idiomas\Inglês`, sem MP3/ZIP da Wizard, sem `.gdoc`, sem o prompt do parceiro de prática e, da pasta "Inglês — Gramática Prática", só a grade. Novas lições ou CSV entram copiando para a mesma estrutura.
