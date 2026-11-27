// Serviço C em Node: consome o tópico `pagamentos` no próprio grupo (grupo-c por padrão).
// Grupo diferente do grupo-b = recebe todas as mensagens de novo (pub/sub). Grupo novo
// começa do offset 0 (earliest) = lê o histórico, mesmo o que o grupo-b já leu (replay).
//
// Uso: node consumer.js [grupo]
const { Kafka } = require("@confluentinc/kafka-javascript").KafkaJS;

const TOPICO = "pagamentos";
const GRUPO = process.argv[2] || "grupo-c";
const BROKER = "localhost:9092";
const NOME = `C/node|${GRUPO}`;

async function main() {
  const consumer = new Kafka().consumer({
    "bootstrap.servers": BROKER,
    "group.id": GRUPO,
    "auto.offset.reset": "earliest",
  });

  await consumer.connect();
  await consumer.subscribe({ topics: [TOPICO] });
  console.log(`[${NOME}] aguardando mensagens...`);

  await consumer.run({
    eachMessage: async ({ partition, message }) => {
      const p = JSON.parse(message.value.toString());
      console.log(
        `[${NOME}] partição ${partition} offset ${String(message.offset).padStart(3)} -> ` +
          `pagamento ${String(p.id).padStart(3)} (${p.tipo.padEnd(6)}) R$ ${p.valor.toFixed(2)}`
      );
    },
  });

  process.on("SIGINT", async () => {
    await consumer.disconnect();
    process.exit(0);
  });
}

main().catch((err) => {
  console.error(`[${NOME}] erro:`, err);
  process.exit(1);
});
