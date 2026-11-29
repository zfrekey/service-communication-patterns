// Cliente REST em Node.js.
// Nao precisa de nenhuma biblioteca: usa o fetch nativo (Node 18+) e JSON.

const BASE = process.env.SERVIDOR || 'http://localhost:8000';
const TOKEN = 'Bearer token-sd-2026';

const secao = (texto) => console.log(`\n=== ${texto} ===`);
const fmt = (t) => `#${t.id} ${t.titulo.padEnd(30)} [${t.status}] (criada por: ${t.criada_por})`;

async function requisitar(metodo, caminho, { corpo, token, cabecalhos = {} } = {}) {
  const headers = { 'X-Cliente': 'node', ...cabecalhos };
  if (token) headers.Authorization = token;
  if (corpo !== undefined) headers['Content-Type'] = 'application/json';

  const resposta = await fetch(BASE + caminho, {
    method: metodo,
    headers,
    body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
  });

  const texto = await resposta.text();
  let dados = null;
  try {
    dados = texto ? JSON.parse(texto) : null;
  } catch {
    dados = texto;
  }
  console.log(`  ${metodo.padEnd(6)} ${caminho.padEnd(36)} -> ${resposta.status} ${resposta.statusText}`);
  return { status: resposta.status, headers: resposta.headers, dados };
}

async function main() {
  console.log(`Cliente REST (Node.js ${process.version}) acessando ${BASE}`);

  secao('1. Descoberta (HATEOAS): GET /');
  const raiz = await requisitar('GET', '/');
  console.log('  links oferecidos pela API:', raiz.dados.links);

  secao('2. POST /tarefas (criar) -> 201 Created');
  const criada = await requisitar('POST', '/tarefas', {
    token: TOKEN,
    corpo: { titulo: 'Tarefa criada pelo Node', descricao: 'Interoperabilidade' },
  });
  console.log('  Location:', criada.headers.get('location'));
  console.log('  corpo   :', fmt(criada.dados));
  const id = criada.dados.id;

  secao('3. GET /tarefas/{id} com cache (ETag)');
  const primeira = await requisitar('GET', `/tarefas/${id}`);
  const etag = primeira.headers.get('etag');
  console.log('  ETag recebido:', etag);
  await requisitar('GET', `/tarefas/${id}`, { cabecalhos: { 'If-None-Match': etag } });
  console.log('  304 = "nao mudou, use sua copia": nenhum corpo trafegou na rede');

  secao('4. PATCH (parcial) e PUT (substitui tudo)');
  const parcial = await requisitar('PATCH', `/tarefas/${id}`, { token: TOKEN, corpo: { status: 'em_andamento' } });
  console.log('  depois do PATCH:', fmt(parcial.dados));
  const total = await requisitar('PUT', `/tarefas/${id}`, {
    token: TOKEN,
    corpo: { titulo: 'Tarefa do Node (editada)', descricao: 'via PUT', status: 'concluida' },
  });
  console.log('  depois do PUT  :', fmt(total.dados));

  secao('5. GET /tarefas com filtro e paginacao (query string)');
  const pagina = await requisitar('GET', '/tarefas?status=pendente&pagina=1&tamanho=2');
  console.log(`  total de pendentes: ${pagina.dados.total}`);
  pagina.dados.itens.forEach((t) => console.log('   ', fmt(t)));
  console.log('  links de navegacao:', pagina.dados.links);

  secao('6. Erros com codigos de status HTTP');
  const e404 = await requisitar('GET', '/tarefas/999');
  console.log('    ', e404.dados.detail);
  const e401 = await requisitar('POST', '/tarefas', { corpo: { titulo: 'sem token' } });
  console.log('    ', e401.dados.detail);
  const e422 = await requisitar('POST', '/tarefas', { token: TOKEN, corpo: { titulo: '' } });
  console.log('     corpo invalido:', e422.dados.detail[0].msg);

  secao('7. DELETE -> 204 No Content');
  const temporaria = await requisitar('POST', '/tarefas', { token: TOKEN, corpo: { titulo: 'Tarefa temporaria' } });
  await requisitar('DELETE', `/tarefas/${temporaria.dados.id}`, { token: TOKEN });
  await requisitar('GET', `/tarefas/${temporaria.dados.id}`);

  secao('Estado final no servidor');
  const todas = await requisitar('GET', '/tarefas');
  todas.dados.itens.forEach((t) => console.log('   ', fmt(t)));
}

main().catch((e) => {
  console.error('Falha:', e.message);
  process.exit(1);
});
