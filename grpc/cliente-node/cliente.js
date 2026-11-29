// Cliente gRPC em Node.js.
// Usa o MESMO arquivo .proto do servidor Python: o stub e gerado em tempo de execucao.

const path = require('path');
const grpc = require('@grpc/grpc-js');
const protoLoader = require('@grpc/proto-loader');

const ENDERECO = process.env.SERVIDOR || 'localhost:50051';
const TOKEN = 'Bearer token-sd-2026';

const definicao = protoLoader.loadSync(path.join(__dirname, '..', 'proto', 'tarefas.proto'), {
  keepCase: true,
  longs: String,
  enums: String,
  defaults: true,
  oneofs: true,
});
const { tarefas } = grpc.loadPackageDefinition(definicao);
const cliente = new tarefas.TarefaService(ENDERECO, grpc.credentials.createInsecure());

// ---------- auxiliares ----------

function metadata(token = TOKEN) {
  const md = new grpc.Metadata(); // equivalente aos cabecalhos HTTP
  md.add('authorization', token);
  md.add('x-cliente', 'node');
  return md;
}

const secao = (texto) => console.log(`\n=== ${texto} ===`);
const fmt = (t) => `#${t.id} ${t.titulo.padEnd(30)} [${t.status}] (criada por: ${t.criada_por})`;
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
const nomeErro = (codigo) => Object.keys(grpc.status).find((k) => grpc.status[k] === codigo);

function opcoes(deadlineMs) {
  return deadlineMs ? { deadline: Date.now() + deadlineMs } : {};
}

async function tentar(descricao, fn) {
  try {
    await fn();
    console.log(`  ${descricao}: OK`);
  } catch (e) {
    console.log(`  ${descricao}: erro ${nomeErro(e.code)} (codigo ${e.code}) -> "${e.details}"`);
  }
}

// ---------- 1) Unario ----------

function unario(metodo, pedido, { token, deadlineMs } = {}) {
  return new Promise((resolve, reject) => {
    cliente[metodo](pedido, metadata(token), opcoes(deadlineMs), (erro, resposta) =>
      erro ? reject(erro) : resolve(resposta),
    );
  });
}

// ---------- 2) Server streaming ----------

function listar(filtro = {}, deadlineMs) {
  return new Promise((resolve, reject) => {
    const chamada = cliente.ListarTarefas(filtro, metadata(), opcoes(deadlineMs));
    chamada.on('data', (t) => console.log('  <- recebido do stream:', fmt(t)));
    chamada.on('end', resolve);
    chamada.on('error', reject);
  });
}

// ---------- 3) Client streaming ----------

function criarVarias(novas) {
  return new Promise((resolve, reject) => {
    const chamada = cliente.CriarVariasTarefas(metadata(), (erro, resumo) =>
      erro ? reject(erro) : resolve(resumo),
    );
    (async () => {
      for (const nova of novas) {
        console.log(`  -> enviando no stream: '${nova.titulo}'`);
        chamada.write(nova);
        await esperar(400);
      }
      chamada.end(); // avisa o servidor que o fluxo terminou
    })();
  });
}

// ---------- 4) Bidirecional ----------

function atualizarStatus(pedidos) {
  return new Promise((resolve, reject) => {
    const chamada = cliente.AtualizarStatus(metadata());
    chamada.on('data', (evento) => console.log(`  <- servidor: ${evento.mensagem}`));
    chamada.on('end', resolve);
    chamada.on('error', reject);
    (async () => {
      for (const p of pedidos) {
        console.log(`  -> enviando: tarefa #${p.id} para ${p.novo_status}`);
        chamada.write(p);
        await esperar(400);
      }
      chamada.end();
    })();
  });
}

// ---------- demonstracao ----------

async function main() {
  console.log(`Cliente gRPC (Node.js ${process.version}) conectando em ${ENDERECO}`);

  secao('1. Unario: CriarTarefa e BuscarTarefa');
  const criada = await unario('CriarTarefa', { titulo: 'Tarefa criada pelo Node', descricao: 'Interoperabilidade' });
  console.log('  CriarTarefa  ->', fmt(criada));
  const buscada = await unario('BuscarTarefa', { id: criada.id });
  console.log('  BuscarTarefa ->', fmt(buscada));

  secao('2. Server streaming: ListarTarefas');
  await listar();

  secao('3. Client streaming: CriarVariasTarefas');
  const resumo = await criarVarias([
    { titulo: 'Node: estudar HTTP/2', descricao: '' },
    { titulo: 'Node: estudar Protobuf', descricao: '' },
    { titulo: 'Node: revisar o .proto', descricao: '' },
  ]);
  console.log(`  <- resumo do servidor: ${resumo.quantidade} tarefas criadas (ids ${resumo.ids.join(', ')})`);

  secao('4. Bidirecional: AtualizarStatus');
  await atualizarStatus([
    { id: criada.id, novo_status: 'EM_ANDAMENTO' },
    { id: resumo.ids[0], novo_status: 'CONCLUIDA' },
    { id: 999, novo_status: 'CONCLUIDA' },
    { id: criada.id, novo_status: 'CONCLUIDA' },
  ]);

  secao('5. Erros com status codes do gRPC');
  await tentar('BuscarTarefa id 999   ', () => unario('BuscarTarefa', { id: 999 }));
  await tentar('CriarTarefa sem titulo', () => unario('CriarTarefa', { titulo: '' }));
  await tentar('Token errado          ', () => unario('BuscarTarefa', { id: 1 }, { token: 'Bearer errado' }));

  secao('6. Deadline: ListarTarefas com prazo de 1,2 s');
  await tentar('ListarTarefas', () => listar({}, 1200));

  cliente.close();
}

main().catch((e) => {
  console.error('Falha:', e.message);
  process.exit(1);
});
