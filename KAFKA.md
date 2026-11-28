# Kafka

Estudo do Kafka como log distribuído de eventos e da sua diferença em relação ao RabbitMQ, com demonstração planejada para 5 min (limite de 6), tudo local, com a teoria de como funciona em destaque.

## Cenário
- **Serviço A** (producer, Python) publica pagamentos `{ id, valor, tipo }` no tópico `pagamentos` (3 partições), usando o `tipo` como chave.
- **Serviço B** (consumer Python, grupo `grupo-b`) e **Serviço C** (consumer em segunda linguagem, grupo `grupo-c`) leem o mesmo tópico.
- Broker: Kafka em modo KRaft (sem ZooKeeper), via `docker-compose.yml`.

## Ambiente da gravação: tudo local
Decidido: broker, producer e consumers rodam no notebook, como no RabbitMQ. O desacoplamento aparece nos processos separados, cada um só conhecendo o broker.

O compose publica as portas só em `127.0.0.1` (o Kafka daqui não tem autenticação). Memória: o Kafka usa ~1 GB.

**Tela:** VS Code em tela cheia, editor em cima e três terminais embaixo, nomeados "A (producer)", "B1" e "B2 / C".

| Cena | A (producer) | B1 | B2 / C |
|---|---|---|---|
| Partição, chave e offset | `producer.py --quantidade 9` | | |
| Consumer group | `producer.py --quantidade 6` | `consumer.py --nome B1` | `consumer.py --nome B2`; depois Ctrl+C |
| Pub/sub, replay e interoperabilidade | | | `node consumer.js` (grupo-c) |

## Características a demonstrar
| Característica | Demo | O que aparece na tela |
|---|---|---|
| Tópico, partição, offset | A publica e loga partição/offset de cada mensagem | Mesma chave sempre na mesma partição |
| Ordem por partição | Vários pagamentos `pix` em sequência | Ordem mantida dentro da partição |
| Consumer group | Duas instâncias de B no `grupo-b` | Partições divididas entre elas |
| Rebalanceamento | Derrubar uma instância de B | A outra assume as partições |
| Pub/sub | `grupo-c` (Node) no mesmo tópico que o `grupo-b` | Recebe tudo de novo |
| Replay | O `grupo-c` sobe depois de o `grupo-b` já ter lido, com `auto.offset.reset=earliest` | Lê o histórico desde o offset 0; ler não apaga |
| Interoperabilidade | C em outra linguagem | JSON como contrato entre linguagens |

## Roteiro do vídeo (planejado para 5:00; limite de 6 min)
Fala completa e linhas de código de cada cena: [kafka/ROTEIRO-FALA.md](kafka/ROTEIRO-FALA.md).

O vídeo é organizado em torno dos 4 tópicos do trabalho ([PLANO.md](PLANO.md), "Objetivo"), com a teoria de **como funciona** em destaque:

| Tópico | Onde aparece |
|---|---|
| Como funciona (modelo, conceitos centrais, garantias) | Cena 1 inteira; ordem por partição na 2; commit de offset na 3 |
| Vantagens (distribuição, desacoplamento, desempenho) | Distribuição na 3, desacoplamento na 4, resumo na 5 |
| Interoperabilidade | Cena 4 (consumer em Node) |
| Paradigma de comunicação | Pub/sub com log na 4; resumo na 5 |

| Tempo | Cena | Código / demo | Fala |
|---|---|---|---|
| 0:00-1:10 | 1. Como funciona (teoria) | Diagrama | MOM assíncrono persistente; log append-only; tópico, partição, offset; consumer lê pela posição; ler não apaga; retenção |
| 1:10-1:55 | 2. Partição, chave e offset | `producer.py`: `produce` com `key`; rodar | Chave → partição; ordem só dentro da partição; offset |
| 1:55-2:55 | 3. Consumer group | `consumer.py`: `group.id`, commit manual, `subscribe`; B1 e B2 dividem; Ctrl+C no B2 | Distribuição; paralelismo limitado às partições; rebalanceamento |
| 2:55-3:55 | 4. Pub/sub, replay e interoperabilidade | `consumer.js`; Node no `grupo-c` lê tudo desde o offset 0 | Grupo diferente recebe tudo; ler não apaga; desacoplamento no tempo; JSON entre linguagens |
| 3:55-5:00 | 5. Paradigma, vantagens e Kafka x RabbitMQ | Diagrama e tabela abaixo | Assíncrono, pub/sub com log; distribuição, desacoplamento, desempenho; 4 linhas da comparação |

## Material da aula 6 (citar no vídeo)
O Kafka **não aparece pelo nome** nos slides `Aula06-sd-comunicacao.pdf`. Ele entra pelos conceitos de comunicação persistente assíncrona, MOM e publica/subscreve, que devem ser citados **exatamente como o professor escreveu**. A coluna "Cena" diz onde cada um entra no roteiro.

| Cena | Como está na aula |
|---|---|
| 1. Como funciona | Comunicação Persistente: "Uma mensagem é armazenada pelo middleware de comunicação durante o tempo que for necessário para entregá-la ao receptor"; "A aplicação receptora não precisa estar em execução no momento da apresentação da mensagem" → no Kafka a mensagem fica até **depois** da entrega (retenção) |
| 1. Como funciona | Comunicação Assíncrona: "Remetente continua sua execução imediatamente após ter apresentado sua mensagem para transmissão" |
| 1. Como funciona | MOM: "Proporciona comunicação assíncrona persistente"; "Oferecem capacidade de armazenamento de médio prazo para mensagens, sem exigir que o remetente ou receptor estejam ativos durante a transmissão da mensagem" |
| 1. Como funciona | Message broker: "atua como intermediário entre os produtores e consumidores de mensagens" |
| 5. Fechamento | "Não há garantias de QUANDO ou SE a mensagem será lida pelo receptor"; "Comportamento determinado pelo destinatário."; "Comunicação fracamente acoplada em relação ao tempo" → no Kafka quem decide quando ler é o consumer (offset) |
| 4. Pub/sub e replay | "Tão logo uma mensagem tenha sido depositada em uma fila, ali permanecerá até ser removida, independentemente de seu remetente ou receptor estar em execução" → contraste: no Kafka ler não remove; só a retenção remove |
| 4. Pub/sub e replay | ZeroMQ publica/subscreve: "Os clientes se inscrevem em mensagens específicas e apenas as mensagens às quais o cliente se inscreveu serão transmitidas."; "Se um servidor estiver publicando mensagens para as quais ninguém se inscreveu, essas mensagens serão perdidas." → contraste: no Kafka um grupo novo lê o histórico (replay), nada se perde por falta de inscrito |
| 3. Consumer group | ZeroMQ pipeline: "Um socket Push distribuirá as mensagens enviadas para seus clientes Pull de forma equilibrada (round-robin)." → comparar com a divisão de partições dentro de um consumer group |
| 2. Partição e offset | Fluxo: "As mensagens estão relacionadas uma com as outras pela ordem ou pela relação temporal" → a partição é um fluxo ordenado |
| 5. Fechamento | "O servidor RabbitMQ é uma das implementações mais populares do AMQP."; "Uma exchange nunca armazena mensagens; ela apenas garante que uma mensagem seja colocada em uma fila apropriada." → no Kafka não há exchange: o producer escreve direto no tópico e a chave decide a partição |

**Classificação nos eixos da aula**: persistente (o log fica em disco, mesmo depois da leitura), assíncrona, confiável com commit de offset e replicação, discreta por mensagem com cada partição formando um fluxo ordenado.

**Além do material** (quase todo o vídeo): log distribuído append-only, retenção, partições e chave, offset, consumer groups e rebalanceamento, replay, KRaft.

**Cortado do vídeo** para caber no tempo: consumer ocioso (vira uma frase), lag, commit manual e reentrega (repetiria a demo de ack do RabbitMQ), replicação/líder/ISR e exactly-once (com um broker só, não dá para mostrar).

## Implementação (em ordem; só avança quando a etapa anterior funciona)
1. **Básico:** broker, tópico, A e B rodando.
2. **Consumer groups e pub/sub:** o mesmo consumer com outros `group.id`.
3. **Serviço C em segunda linguagem**, em grupo próprio.
4. **Replay:** grupo novo lendo desde o início.

Lag e commit manual com reentrega saíram do vídeo; o `consumer.py` já tem commit manual e `--cair-apos`, mas não precisam ser testados para a gravação.

## Conceitos-chave
- **Tópico, partição, offset:** ler uma mensagem não a apaga.
- **Chave e ordem:** mesma chave vai para a mesma partição; a ordem só vale dentro da partição.
- **Consumer group:** cada partição é lida por um consumer do grupo; consumers além do número de partições ficam ociosos.
- **Pub/sub:** grupos diferentes recebem tudo; o mesmo grupo divide.
- **Commit de offset:** o consumer controla onde parou.

## Teoria (pontos de fala)
1. Log distribuído append-only e retenção.
2. Broker, tópico, partição, offset.
3. Chave, partição e ordem.
4. Consumer groups e rebalanceamento.

## Kafka vs RabbitMQ
No vídeo entram só as 4 primeiras linhas; o resto fica como referência.

| Aspecto | Kafka | RabbitMQ |
|---|---|---|
| Modelo | Log distribuído append-only | Fila com broker que roteia |
| Após o consumo | Mensagem permanece (retenção por tempo/tamanho) | Mensagem removida após ack |
| Replay | Sim, de qualquer offset | Não (já saiu da fila) |
| Quem controla a leitura | Consumer (offset) | Broker (entrega e ack) |
| Roteamento | Simples: tópico + chave | Rico: direct, fanout, topic, headers |
| Paralelismo | Limitado ao número de partições | Quantos consumers quiser na fila |
| Prioridade | Não tem | Tem (`x-max-priority`) |
| Ordem | Por partição | Por fila |
| Uso típico | Streaming de eventos, alto volume, reprocessamento | Distribuição de tarefas, roteamento flexível |

## Fora do escopo
Fora do vídeo: consumer ocioso (só uma frase), lag, commit manual e reentrega, replicação/líder/ISR, exactly-once.

Nunca esteve no plano: Dead Letter Topic, administração de cluster, tuning, Kafka Streams, Kafka Connect, transações.

## Estrutura da pasta
```
kafka/
  README.md
  docker-compose.yml   # broker KRaft
  requirements.txt     # confluent-kafka
  package.json         # kafkajs
  producer.py          # Serviço A: loga partição e offset de cada mensagem
  consumer.py          # Serviço B: --grupo, --offset earliest|latest, commit manual
  consumer.js          # Serviço C em Node
  comandos.sh          # criar tópico, descrever grupos (lag), listar partições
```

## Como rodar
```bash
docker compose up -d
./comandos.sh criar-topico                 # pagamentos, 3 partições
python consumer.py --grupo grupo-b         # rodar em 2 terminais para dividir partições
node consumer.js grupo-c
python producer.py --quantidade 20
python consumer.py --grupo replay         # grupo novo: lê o histórico desde o início
```

## Estado atual
Arquivos em `kafka/`:
- `docker-compose.yml`: broker KRaft.
- `comandos.sh`: criar tópico, ver offsets, lag e grupos.
- `producer.py`: Serviço A com chave = tipo. Testado: cartao → partição 0, pix → 1, boleto → 2.
- `consumer.py`: Serviço B com commit manual, `--cair-apos` e rebalanceamento rápido. Ainda não testado.

- `consumer.js`: Serviço C em Node (`@confluentinc/kafka-javascript`), grupo `grupo-c` por padrão, lendo desde o início. Sintaxe e carregamento do módulo conferidos; ainda não testado contra o broker.
- `diagrama.svg` / `diagrama.png`: diagrama da cena de teoria.

Pendente para a gravação: ensaiar com o broker local o `consumer.py` (divisão de partições e rebalanceamento) e o `consumer.js` (grupo-c lendo o histórico).
