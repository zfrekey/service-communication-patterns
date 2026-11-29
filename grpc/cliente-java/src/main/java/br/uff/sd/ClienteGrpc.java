package br.uff.sd;

import br.uff.sd.tarefas.AtualizacaoStatus;
import br.uff.sd.tarefas.EventoTarefa;
import br.uff.sd.tarefas.FiltroTarefas;
import br.uff.sd.tarefas.NovaTarefa;
import br.uff.sd.tarefas.ResumoCriacao;
import br.uff.sd.tarefas.StatusTarefa;
import br.uff.sd.tarefas.Tarefa;
import br.uff.sd.tarefas.TarefaId;
import br.uff.sd.tarefas.TarefaServiceGrpc;
import io.grpc.ManagedChannel;
import io.grpc.ManagedChannelBuilder;
import io.grpc.Metadata;
import io.grpc.StatusRuntimeException;
import io.grpc.stub.MetadataUtils;
import io.grpc.stub.StreamObserver;

import java.util.Iterator;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Cliente gRPC em Java.
 * As classes Tarefa, NovaTarefa, TarefaServiceGrpc etc. sao GERADAS pelo Maven
 * a partir do mesmo arquivo ../proto/tarefas.proto usado pelo servidor Python.
 */
public class ClienteGrpc {

    static final String TOKEN = "Bearer token-sd-2026";
    static final Metadata.Key<String> AUTORIZACAO =
            Metadata.Key.of("authorization", Metadata.ASCII_STRING_MARSHALLER);
    static final Metadata.Key<String> CLIENTE =
            Metadata.Key.of("x-cliente", Metadata.ASCII_STRING_MARSHALLER);

    public static void main(String[] args) throws Exception {
        String endereco = System.getenv().getOrDefault("SERVIDOR", "localhost:50051");
        ManagedChannel canal = ManagedChannelBuilder.forTarget(endereco).usePlaintext().build();
        System.out.println("Cliente gRPC (Java " + Runtime.version() + ") conectando em " + endereco);

        // Stub bloqueante (sincrono) e stub assincrono, ambos gerados a partir do .proto
        var bloqueante = TarefaServiceGrpc.newBlockingStub(canal).withInterceptors(comToken(TOKEN));
        var assincrono = TarefaServiceGrpc.newStub(canal).withInterceptors(comToken(TOKEN));

        // ---------- 1) Unario ----------
        secao("1. Unario: CriarTarefa e BuscarTarefa");
        Tarefa criada = bloqueante.criarTarefa(NovaTarefa.newBuilder()
                .setTitulo("Tarefa criada pelo Java")
                .setDescricao("Interoperabilidade")
                .build());
        System.out.println("  CriarTarefa  -> " + fmt(criada));
        Tarefa buscada = bloqueante.buscarTarefa(TarefaId.newBuilder().setId(criada.getId()).build());
        System.out.println("  BuscarTarefa -> " + fmt(buscada));

        // ---------- 2) Server streaming ----------
        secao("2. Server streaming: ListarTarefas");
        Iterator<Tarefa> stream = bloqueante.listarTarefas(FiltroTarefas.getDefaultInstance());
        while (stream.hasNext()) {
            System.out.println("  <- recebido do stream: " + fmt(stream.next()));
        }

        // ---------- 3) Client streaming ----------
        secao("3. Client streaming: CriarVariasTarefas");
        CountDownLatch fimEnvio = new CountDownLatch(1);
        int[] idsCriados = new int[1];
        StreamObserver<NovaTarefa> envio = assincrono.criarVariasTarefas(new StreamObserver<>() {
            public void onNext(ResumoCriacao resumo) {
                idsCriados[0] = resumo.getIds(0);
                System.out.println("  <- resumo do servidor: " + resumo.getQuantidade()
                        + " tarefas criadas (ids " + resumo.getIdsList() + ")");
            }
            public void onError(Throwable t) { System.out.println("  erro: " + t.getMessage()); fimEnvio.countDown(); }
            public void onCompleted() { fimEnvio.countDown(); }
        });
        for (String titulo : List.of("Java: estudar stubs", "Java: estudar Netty", "Java: testar deadline")) {
            System.out.println("  -> enviando no stream: '" + titulo + "'");
            envio.onNext(NovaTarefa.newBuilder().setTitulo(titulo).build());
            Thread.sleep(400);
        }
        envio.onCompleted(); // avisa o servidor que o fluxo terminou
        fimEnvio.await(10, TimeUnit.SECONDS);

        // ---------- 4) Bidirecional ----------
        secao("4. Bidirecional: AtualizarStatus");
        CountDownLatch fimBidi = new CountDownLatch(1);
        StreamObserver<AtualizacaoStatus> bidi = assincrono.atualizarStatus(new StreamObserver<>() {
            public void onNext(EventoTarefa evento) { System.out.println("  <- servidor: " + evento.getMensagem()); }
            public void onError(Throwable t) { System.out.println("  erro: " + t.getMessage()); fimBidi.countDown(); }
            public void onCompleted() { fimBidi.countDown(); }
        });
        int[][] pedidos = {
                {criada.getId(), StatusTarefa.EM_ANDAMENTO_VALUE},
                {idsCriados[0], StatusTarefa.CONCLUIDA_VALUE},
                {criada.getId(), StatusTarefa.CONCLUIDA_VALUE},
        };
        for (int[] p : pedidos) {
            StatusTarefa novo = StatusTarefa.forNumber(p[1]);
            System.out.println("  -> enviando: tarefa #" + p[0] + " para " + novo);
            bidi.onNext(AtualizacaoStatus.newBuilder().setId(p[0]).setNovoStatus(novo).build());
            Thread.sleep(400);
        }
        bidi.onCompleted();
        fimBidi.await(10, TimeUnit.SECONDS);

        // Filtro: so as concluidas (mostra tarefas concluidas por qualquer cliente)
        secao("   ListarTarefas filtrando por CONCLUIDA");
        bloqueante.listarTarefas(FiltroTarefas.newBuilder()
                        .setFiltrarPorStatus(true).setStatus(StatusTarefa.CONCLUIDA).build())
                .forEachRemaining(t -> System.out.println("  <- " + fmt(t)));

        // ---------- 5) Erros ----------
        secao("5. Erros com status codes do gRPC");
        tentar("BuscarTarefa id 999   ", () -> bloqueante.buscarTarefa(TarefaId.newBuilder().setId(999).build()));
        tentar("CriarTarefa sem titulo", () -> bloqueante.criarTarefa(NovaTarefa.newBuilder().setTitulo("").build()));
        var semPermissao = TarefaServiceGrpc.newBlockingStub(canal).withInterceptors(comToken("Bearer errado"));
        tentar("Token errado          ", () -> semPermissao.buscarTarefa(TarefaId.newBuilder().setId(1).build()));

        // ---------- 6) Deadline ----------
        secao("6. Deadline: ListarTarefas com prazo de 1,2 s");
        tentar("ListarTarefas", () -> bloqueante.withDeadlineAfter(1200, TimeUnit.MILLISECONDS)
                .listarTarefas(FiltroTarefas.getDefaultInstance())
                .forEachRemaining(t -> System.out.println("  <- " + fmt(t))));

        canal.shutdown().awaitTermination(5, TimeUnit.SECONDS);
    }

    // ---------- auxiliares ----------

    /** Anexa a metadata (equivalente aos cabecalhos HTTP) em todas as chamadas. */
    static io.grpc.ClientInterceptor comToken(String token) {
        Metadata md = new Metadata();
        md.put(AUTORIZACAO, token);
        md.put(CLIENTE, "java");
        return MetadataUtils.newAttachHeadersInterceptor(md);
    }

    static void secao(String texto) {
        System.out.println("\n=== " + texto + " ===");
    }

    static String fmt(Tarefa t) {
        return String.format("#%d %-30s [%s] (criada por: %s)",
                t.getId(), t.getTitulo(), t.getStatus(), t.getCriadaPor());
    }

    static void tentar(String descricao, Runnable acao) {
        try {
            acao.run();
            System.out.println("  " + descricao + ": OK");
        } catch (StatusRuntimeException e) {
            System.out.println("  " + descricao + ": erro " + e.getStatus().getCode()
                    + " (codigo " + e.getStatus().getCode().value() + ") -> \""
                    + e.getStatus().getDescription() + "\"");
        }
    }
}
