# RabbitMQ

Estudo do RabbitMQ como middleware de mensagens, **limitado ao que a aula 6 ensinou**: os três tipos de exchange (direct, fanout e topic), mensagens persistentes x transientes e confirmação (aceita/rejeitada). Cada característica aparece **executando** na demonstração, com as linhas de código responsáveis mostradas antes (~5:30 de um limite de 6 min).

## Cenário
- **Serviço A** (producer, Python com `pika`) publica pagamentos `{ id, valor, tipo }`.
- **Serviços B, C, D** (consumers) recebem e imprimem `"[B] recebeu pagamento 3 (pix)"`.
- Um dos consumers em segunda linguagem (Node com `amqplib` ou Java) para mostrar interoperabilidade.
- Broker: `rabbitmq:4-management` (AMQP na 5672, painel em http://localhost:15672).

## Ambiente da gravação: tudo local
Decidido: broker, producer e consumers rodam no notebook. O desacoplamento aparece nos processos separados (A, B e C em terminais diferentes, cada um só conhecendo o broker).

O compose publica as portas só em `127.0.0.1`, então nada fica exposto na rede (Wi-Fi da faculdade inclusive).

**Tela:** VS Code em tela cheia, editor em cima e três terminais embaixo, nomeados "A (producer)", "B" e "C". O painel web não é usado no vídeo: tudo é provado pela saída dos consumers nos terminais.

| Cena | A (producer) | B | C |
|---|---|---|---|
| Roteamento | `python -m roteamento.*` | | |
| Persistente x transiente | producer e `docker compose restart rabbitmq` | `consumer.py --fila duravel` | |
| Com e sem confirmação | producer | `consumer.py` com `--cair-apos` | `consumer.py --nome C` recebe a reentrega |
| Interoperabilidade | producer com `--intervalo 0.2` | `consumer.py` | `node consumer.js` |

## Requisitos e como provar cada um
| Requisito | Demo | O que aparece na tela |
|---|---|---|
| Direct | A publica com chave `pix`, `cartao` ou `boleto`; B ligado a `pix`, C a `cartao`, D a `pix` e `boleto` | Cada consumer só recebe a sua chave; `pix` vai para B e D (vira fanout, como diz a aula) |
| Fanout | A publica uma vez; B, C e D ligados à exchange | Os três recebem a mesma mensagem |
| Topic | Chave `pagamento.<tipo>.<status>`; B em `pagamento.pix.*`, C em `*.*.negado`, D em `#` | Tabela de quem recebeu cada mensagem |
| Persistente | Fila durável + `delivery_mode=2`; reiniciar o broker | Mensagem continua na fila |
| Transiente | `delivery_mode=1` | Mensagem some após o restart |
| Sem confirmação | `auto_ack=True`; matar B no meio | Mensagens perdidas |
| Com confirmação | Ack manual; matar B antes do ack | Mensagem volta para a fila e vai para C (`redelivered=True`) |

### Detalhes que fazem a demo funcionar
- **Persistência exige as duas coisas:** fila durável **e** mensagem persistente.
- **Confirmação com `--prefetch 1`:** sem limite, o broker empurra todas as mensagens para B de uma vez; com 1, só a mensagem sem ack volta para a fila e vai para C.
- **Restart sem perder dados:** fixar `hostname:` no `docker-compose.yml` (o nome do nó depende dele), usar volume em `/var/lib/rabbitmq` e `docker compose restart` em vez de `down`.
- **RabbitMQ 4.x:** fila clássica não durável e não exclusiva está depreciada; para fila transiente, usar `exclusive`/`auto_delete`.

## Roteiro do vídeo (~5:30 em ritmo natural; limite de 6 min)
Fala completa e linhas de código de cada cena: [rabbitmq/ROTEIRO-FALA.md](rabbitmq/ROTEIRO-FALA.md).

O vídeo é organizado em torno dos 4 tópicos do trabalho ([PLANO.md](PLANO.md), "Objetivo"), com a teoria de **como funciona** em destaque:

| Tópico | Onde aparece |
|---|---|
| Como funciona (modelo, conceitos centrais, garantias) | Cena 1 inteira; garantias nas cenas 4 e 5 |
| Vantagens (distribuição, desacoplamento, desempenho) | Desacoplamento e desempenho na 4, distribuição na 6 |
| Interoperabilidade | Cena 6 |
| Paradigma de comunicação | Assíncrono x request/response na 1, publica/assina na 3, ponto a ponto na 6 |

| Tempo | Cena | Código / demo | Fala |
|---|---|---|---|
| 0:00-1:35 | 1. Como funciona | Diagrama; barra lateral com a pasta `rabbitmq` | MOM assíncrono persistente (x request/response); AMQP; exchange, binding, fila, ack; organização do código |
| 1:35-2:10 | 2. Direct | `direct.py`: bindings; rodar | Chave exata; mesma chave em várias filas vira fanout |
| 2:10-2:55 | 3. Fanout e topic | `fanout.py` e `topic.py`: bindings; rodar | Fanout = publica/assina; topic com `*` e `#` |
| 2:55-3:40 | 4. Persistência e desacoplamento | `delivery_mode`; publicar sem consumer; restart | Mensagens esperando sem receptor = desacoplamento no tempo; fila absorve picos = desempenho; fila durável e mensagem persistente |
| 3:40-4:25 | 5. Confirmação | `basic_ack`, `basic_consume`; B cai com e sem ack | Ack automático x manual; reentrega; C assume quando B cai |
| 4:25-5:00 | 6. Interoperabilidade, distribuição e encerramento | `consumer.js`; Python e Node na mesma fila | Dividem 5 e 5 = distribuição, ponto a ponto; AMQP aberto + JSON |

Sem cena de fechamento: paradigma e vantagens são ditos nas cenas em que aparecem. Dá ~5:30 em ritmo natural, dentro do limite de 6 min.

## Material da aula 6 (citar no vídeo)
Trechos da aula `Aula06-sd-comunicacao.pdf`, **exatamente como o professor escreveu**. A coluna "Cena" diz onde cada um entra no roteiro. O RabbitMQ fecha a parte da aula sobre MOM e AMQP; a aula o cita pelo nome.

| Cena | Como está na aula |
|---|---|
| Intro | MOM: "Também conhecido como sistema de enfileiramento de mensagens"; "Proporciona comunicação assíncrona persistente" |
| Intro | "Oferecem capacidade de armazenamento de médio prazo para mensagens, sem exigir que o remetente ou receptor estejam ativos durante a transmissão da mensagem" |
| Intro | "Não há garantias de QUANDO ou SE a mensagem será lida pelo receptor"; "Comunicação fracamente acoplada em relação ao tempo"; "Receptor não precisa estar em execução quando uma mensagem for enviada para sua fila" |
| Intro | "Tão logo uma mensagem tenha sido depositada em uma fila, ali permanecerá até ser removida, independentemente de seu remetente ou receptor estar em execução" |
| Intro | Message broker: "atua como intermediário entre os produtores e consumidores de mensagens"; "Gerencia o roteamento, armazenamento temporário e entrega de mensagens" |
| Intro | "Em 2006, um grupo de trabalho foi formado para alterar essa situação, o que resultou na especificação do Protocolo Avançado de Fila de Mensagens, ou simplesmente AMQP." (motivação: "As soluções de fila de mensagens são, em grande parte, soluções proprietárias.") |
| Intro | "O AMQP permite que um aplicativo estabeleça uma conexão com um gerenciador de filas; uma conexão é um contêiner para vários canais unidirecionais."; "O AMQP pressupõe que o TCP seja utilizado para estabelecer conexões." |
| Intro | "O servidor RabbitMQ é uma das implementações mais populares do AMQP."; "Baseado na versão 0.9 do AMQP, mas oferece suporte total à versão 1.0." |
| Intro | "Em vez de manipular diretamente filas, os produtores entram em contato com uma exchange, que, por sua vez, coloca mensagens em uma ou várias filas." |
| Intro | "Uma exchange nunca armazena mensagens; ela apenas garante que uma mensagem seja colocada em uma fila apropriada." |
| Fanout | Fanout Exchange (Troca de Emissão): "Roteia mensagens para todas as filas vinculadas a ela."; "Ignora completamente a chave de roteamento na mensagem." |
| Direct | Direct Exchange (Troca Direta): "Roteia mensagens para filas com base em uma chave de roteamento."; "A chave de roteamento deve corresponder exatamente à chave especificada na mensagem."; "Se várias filas se associarem à mesma chave, funciona como fanout." → é o caso de B e D ligados a `pix` |
| Topic | Topic Exchange (Troca de Tópico): "Roteia mensagens para filas com base em padrões de chave de roteamento."; "As filas são vinculadas à troca com uma chave de roteamento que inclui padrões (*, #, ...)." |
| Persistente x transiente | "Um aspecto importante do AMQP é o suporte para mensagens persistentes."; "Uma mensagem pode ser marcada como durável, indicando que a fonte espera que qualquer nó intermediário, como uma fila, seja capaz de se recuperar em caso de falha." |
| Persistente x transiente | Persistente: "Uma mensagem é armazenada pelo middleware de comunicação durante o tempo que for necessário para entregá-la ao receptor". Transiente: "Caso o middleware não possa entregar a mensagem, ela será descartada" |
| Com e sem confirmação | "O receptor pode indicar ao remetente se sua mensagem foi aceita (significando que foi processada com sucesso) ou rejeitada." |
| Com e sem confirmação | Passos da transferência: a mensagem fica "em um estado não resolvido" até o receptor informar que concluiu; "como o aplicativo receptor pode indicar à camada de comunicação subjacente do AMQP que concluiu o processamento de uma mensagem, o AMQP possibilita uma confiabilidade real na comunicação de ponta a ponta." |
| Com e sem confirmação | "O controle de fluxo é estabelecido por meio de créditos: um receptor pode informar ao remetente quantas mensagens ele tem permissão para enviar." → é a ideia do `prefetch_count`, usado na demo de confirmação |
| Roteamento / consumer | Interface básica do MOM: "get: bloqueie até que a fila especificada esteja não vazia e retire a primeira mensagem"; "poll: verifique uma fila especificada em busca de mensagens e retire a primeira, se houver. Nunca bloqueie."; "notify: instale um manipulador (callback) a ser chamado quando uma mensagem for colocada em uma fila específica." → `basic_get` é o poll (scripts de roteamento); `basic_consume` com callback é o notify (`consumer.py`) |

**Classificação nos eixos da aula**: assíncrona; persistente ou transiente conforme a fila e a mensagem (as duas demos mostram os dois lados); confiável com ack manual, não-confiável com `auto_ack`; discreta.

**Além do material** (só o mínimo para as demos funcionarem): os nomes `auto_ack` x ack manual e a reentrega, os cuidados de durabilidade no RabbitMQ 4 e o consumer Node, exigido pela interoperabilidade do [PLANO.md](PLANO.md).

**Cortado do vídeo** para ficar no que a aula ensinou: headers e default exchange, round-robin e round-robin ponderado, publisher confirms, prioridade e fair dispatch. O código continua em `rabbitmq/`, mas não entra na gravação.

## Conceitos-chave
- **Exchange, binding, fila:** o producer não publica direto na fila; o broker roteia.
- **Fila compartilhada:** dois consumers na mesma fila dividem as mensagens; é o que permite a mensagem sem ack ir para C.
- **Ack e redelivery:** sem ack, a mensagem volta → at-least-once.
- **Durabilidade:** fila durável + mensagem persistente.
- **Prefetch (QoS):** limite de mensagens não confirmadas por consumer (os "créditos" da aula).

## Teoria (pontos de fala)
1. Middleware orientado a mensagens: comunicação assíncrona, A e B desacoplados no tempo e no espaço.
2. AMQP 0-9-1: conexão, canal, exchange, fila, binding.
3. Os três tipos de exchange da aula (direct, fanout, topic) e quando usar cada um.
4. Garantias de entrega: at-most-once (`auto_ack`) x at-least-once (ack manual).
5. Persistência e seu custo (disco x vazão).
6. Diferença para Kafka: fila que entrega e apaga x log que retém (detalhe no [KAFKA.md](KAFKA.md)).

## Fora do escopo
- Não está na aula 6: headers e default exchange, balanceamento (round-robin e ponderado), publisher confirms, prioridade, fair dispatch.
- Nunca esteve no plano: cluster, quorum queues em detalhe, federation/shovel, streams do RabbitMQ.

## Plano de implementação
Registro do que foi implementado. As partes de headers, default, balanceamento, publisher confirm e prioridade foram feitas antes do corte de escopo: o código fica, mas não entra no vídeo.

### Estrutura da pasta
```
rabbitmq/
  README.md
  docker-compose.yml       # rabbitmq:4-management, hostname fixo, volume nomeado
  requirements.txt         # pika
  package.json             # "type": "module"; amqplib
  comum.py                 # conexão, declaração central das filas, mensagem padrão
  roteamento/direct.py     # cada script: declara exchange, filas e bindings,
  roteamento/fanout.py     # publica um conjunto fixo e imprime a matriz
  roteamento/topic.py      # "mensagem x fila que recebeu"
  roteamento/headers.py
  roteamento/default.py
  producer.py              # Serviço A
  consumer.py              # Serviços B, C, D
  consumer.js              # consumer Node
```

### Etapa 1: broker (`docker-compose.yml`)
```yaml
services:
  rabbitmq:
    image: rabbitmq:4-management
    container_name: rabbitmq
    hostname: rabbit            # o nome do nó (rabbit@rabbit) depende dele; sem isso o restart "esquece" as filas
    ports: ["5672:5672", "15672:15672"]
    volumes: [rabbitmq-dados:/var/lib/rabbitmq]
volumes:
  rabbitmq-dados:
```
- **Pronto quando:** o painel abre em http://localhost:15672 (guest/guest).

### Etapa 2: `comum.py`
- `conectar()`: `pika.BlockingConnection(pika.ConnectionParameters("localhost"))`.
- `FILAS`: dicionário com os argumentos de cada fila usada fora do roteamento, e `declarar_fila(canal, nome)` usando esse dicionário. Producer e consumer declaram a fila do mesmo jeito, o que evita o `PRECONDITION_FAILED` (redeclarar com argumentos diferentes):
  - `trabalho`: durável (balanceamento e ack).
  - `duravel`: durável (persistente x transiente).
  - `prioridade`: durável, `x-max-priority: 10`.
- `pagamento(i)`: devolve `{ id, valor, tipo }`, com tipo em ciclo pix/cartao/boleto.

### Etapa 3: roteamento (`roteamento/*.py`)
Cada script é autocontido e determinístico, para a matriz ser a mesma em todo ensaio:
1. Declara a exchange e as filas `<tipo>.B`, `<tipo>.C`, `<tipo>.D`, e **esvazia** (`queue_purge`) cada uma.
2. Cria os bindings.
3. Publica um conjunto fixo de mensagens, logando a chave ou os headers.
4. Lê cada fila com `basic_get` até esvaziar e imprime a matriz.

Resultado esperado (critério de pronto):

**direct** (`pagamentos.direct`): bindings B←`pix`, C←`cartao`, D←`pix` e `boleto` (uma fila pode ter vários bindings, e a mesma chave pode ir para várias filas).
| Mensagem (chave) | B | C | D |
|---|---|---|---|
| pix | ✔ | | ✔ |
| cartao | | ✔ | |
| boleto | | | ✔ |

**fanout** (`pagamentos.fanout`): B, C e D ligados sem chave. Publicar com chave `qualquer-coisa` e as 3 filas recebem as 2 mensagens.

**topic** (`pagamentos.topic`): B←`pagamento.pix.*`, C←`*.*.negado`, D←`#`.
| Chave | B | C | D |
|---|---|---|---|
| `pagamento.pix.aprovado` | ✔ | | ✔ |
| `pagamento.pix.negado` | ✔ | ✔ | ✔ |
| `pagamento.cartao.aprovado` | | | ✔ |
| `pagamento.boleto.negado` | | ✔ | ✔ |

**headers** (`pagamentos.headers`): B com `x-match: all` (`tipo=pix`, `alto=sim`), C com `x-match: any` (mesmos pares).
| Headers | B (all) | C (any) |
|---|---|---|
| `tipo=pix, alto=sim` | ✔ | ✔ |
| `tipo=pix, alto=nao` | | ✔ |
| `tipo=cartao, alto=sim` | | ✔ |
| `tipo=boleto, alto=nao` | | |

**default** (`""`): publicar com `routing_key="default.B"` chega na fila `default.B`; com `routing_key="nao-existe"`, a mensagem é descartada em silêncio (gancho para os publisher confirms da etapa 6).

### Etapa 4: `producer.py` (Serviço A)
Publica pela default exchange em uma fila de `FILAS`. Opções:
- `--fila`, `--quantidade`, `--inicio` (primeiro id), `--intervalo`.
- `--transiente`: `delivery_mode=1`. O padrão é persistente (`delivery_mode=2`).
- `--confirm`: `channel.confirm_delivery()` + `mandatory=True`. Captura `pika.exceptions.UnroutableError` e `NackError`.
- `--prioridade-aleatoria`: `properties.priority` aleatório de 0 a 9.

Cada publicação imprime `[A] pagamento 5 (pix) prioridade 7 persistente -> fila trabalho`.

### Etapa 5: `consumer.py` (Serviços B, C, D) e balanceamento
Opções:
- `--nome`, `--fila`.
- `--consumers N`: N `basic_consume` **no mesmo canal**, com tags `B#1..B#N`. É o que dá o peso no round-robin ponderado, sem threads (o `BlockingConnection` do pika não é thread-safe).
- `--prefetch P`: `basic_qos(prefetch_count=P)`. Sem a opção, fica sem limite.
- `--processamento S`: `sleep` simulando trabalho. Mantenha bem abaixo de 60 s: o callback bloqueia os heartbeats.
- `--auto-ack`: `auto_ack=True`. O padrão é ack manual depois de processar.
- `--cair-apos N`: processa N mensagens e chama `os._exit(1)` **antes** do ack da última.

Cada entrega imprime `[B#2] pagamento 7 (pix)`, com `(REENTREGA)` quando `method.redelivered` for verdadeiro. No Ctrl+C, imprime o total por consumer tag.

Critérios de pronto, com 20 mensagens na fila `trabalho`:
- **Round-robin:** B (1 consumer) e C (1 consumer) recebem exatamente 10 cada, alternados.
- **Ponderado:** B (`--consumers 3`) e C (`--consumers 1`) recebem 15 e 5.
- **Fair dispatch (bônus):** `--prefetch 1`, B com `--processamento 1` e C com `0.2`. C recebe bem mais.

### Etapa 6: persistência e confirmação (roteiro de testes)
- **Persistente x transiente:** publicar 3 persistentes (ids 1-3) e 3 transientes (`--transiente --inicio 4`) em `duravel`. O painel mostra 6. Depois de `docker compose restart rabbitmq`, mostra 3, e consumir confirma que só restaram os ids 1-3. Confirmar no ensaio que o RabbitMQ 4 descarta as transientes no restart.
- **Sem confirmação:** 10 mensagens em `trabalho`, B com `--auto-ack --processamento 1`. Matar B depois de 2. O broker já tinha empurrado tudo para B, então a fila fica com 0 e 8 mensagens se perdem.
- **Com confirmação:** a mesma coisa sem `--auto-ack`, com `--prefetch 1` e `--cair-apos 2`. A mensagem não confirmada volta para a fila e C a recebe com `(REENTREGA)`. No painel, ela passa de "Unacked" para "Ready".
- **Publisher confirm:** `producer.py --fila nao-existe` imprime "publicado" e a mensagem some. Com `--confirm`, o mesmo comando dá `UnroutableError`.

### Etapa 7: prioridade
- Com nenhum consumer ligado, `producer.py --fila prioridade --quantidade 10 --prioridade-aleatoria` loga a ordem de envio.
- Depois, `consumer.py --fila prioridade --prefetch 1`.
- **Pronto quando:** a ordem de chegada é decrescente em prioridade, e não a ordem de envio.

### Etapa 8: `consumer.js` (interoperabilidade)
- `amqplib`: `connect`, `createChannel`, `assertQueue("trabalho", { durable: true })` com os mesmos argumentos do `comum.py`, `prefetch(1)`, `consume` com `ack` manual.
- Log com prefixo `[C/node]`.
- **Pronto quando:** rodando junto com um `consumer.py` na fila `trabalho`, as mensagens se alternam entre Python e Node.

### Etapa 9: README da pasta
Comandos de cada demo na ordem do roteiro do vídeo, com a saída esperada.

### Armadilhas conhecidas
- **`PRECONDITION_FAILED`:** declarar uma fila que já existe com argumentos diferentes (ex.: sem `x-max-priority`) fecha o canal. Toda declaração passa por `comum.declarar_fila`. Se mudar argumentos, apague a fila no painel.
- **`docker compose down` sem `-v`** mantém o volume, mas sem `hostname` fixo o nó muda de nome e as filas "somem". Para a demo de restart, use `docker compose restart`.
- **Filas de roteamento acumulam** entre ensaios. Os scripts fazem `queue_purge` no início.
- **guest/guest:** o RabbitMQ só aceita o guest via localhost, mas a imagem Docker desliga essa trava (`loopback_users.guest = false`). Por isso o compose publica só em `127.0.0.1`.

## Estado
Implementado em [rabbitmq/](rabbitmq/README.md). Escopo do vídeo reduzido ao conteúdo da aula 6 (direct, fanout, topic, persistência e confirmação). Todos os critérios de pronto foram verificados (RabbitMQ 4, pika 1.3, amqplib 0.10).
- Interoperabilidade: a alternância Python/Node exige `--intervalo` no producer. Sem ele, com `prefetch 1`, quem der o ack primeiro leva a próxima mensagem.
