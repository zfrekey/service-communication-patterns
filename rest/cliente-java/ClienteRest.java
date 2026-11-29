import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Cliente REST em Java.
 * Nao usa nenhuma biblioteca externa: so o HttpClient que ja vem no JDK.
 * Para consumir uma API REST basta saber falar HTTP e montar/ler JSON.
 *
 * Executar: java ClienteRest.java
 */
public class ClienteRest {

    static final String BASE = System.getenv().getOrDefault("SERVIDOR", "http://localhost:8000");
    static final String TOKEN = "Bearer token-sd-2026";
    static final HttpClient http = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .build();

    public static void main(String[] args) throws Exception {
        System.out.println("Cliente REST (Java " + Runtime.version() + ") acessando " + BASE);

        secao("1. GET /tarefas (inclui tarefas criadas por outros clientes)");
        enviar("GET", "/tarefas", null, null, true);

        secao("2. POST /tarefas (criar) -> 201 Created");
        HttpResponse<String> criada = enviar("POST", "/tarefas",
                "{\"titulo\": \"Tarefa criada pelo Java\", \"descricao\": \"Interoperabilidade\"}", TOKEN, true);
        System.out.println("  Location: " + criada.headers().firstValue("location").orElse("-"));
        int id = extrairId(criada.body());

        secao("3. GET /tarefas/" + id + " com cache (ETag)");
        HttpResponse<String> primeira = enviar("GET", "/tarefas/" + id, null, null, false);
        String etag = primeira.headers().firstValue("etag").orElse("");
        System.out.println("  ETag recebido: " + etag);
        enviar("GET", "/tarefas/" + id, null, null, false, "If-None-Match", etag);
        System.out.println("  304 = recurso nao mudou, nenhum corpo trafegou");

        secao("4. PATCH /tarefas/" + id + " (so o status)");
        enviar("PATCH", "/tarefas/" + id, "{\"status\": \"concluida\"}", TOKEN, true);

        secao("5. GET /tarefas?status=concluida (filtro)");
        enviar("GET", "/tarefas?status=concluida", null, null, true);

        secao("6. Erros");
        enviar("GET", "/tarefas/999", null, null, true);
        enviar("DELETE", "/tarefas/" + id, null, "Bearer errado", true);

        secao("7. DELETE -> 204 No Content");
        int temporaria = extrairId(enviar("POST", "/tarefas",
                "{\"titulo\": \"Tarefa temporaria do Java\"}", TOKEN, false).body());
        enviar("DELETE", "/tarefas/" + temporaria, null, TOKEN, true);
        enviar("GET", "/tarefas/" + temporaria, null, null, true);
    }

    /** Monta e envia uma requisicao HTTP. Cada chamada e independente (stateless). */
    static HttpResponse<String> enviar(String metodo, String caminho, String json, String token,
                                       boolean mostrarCorpo, String... cabecalhos) throws Exception {
        HttpRequest.Builder req = HttpRequest.newBuilder(URI.create(BASE + caminho))
                .header("X-Cliente", "java")
                .header("Accept", "application/json");
        if (token != null) req.header("Authorization", token);
        if (cabecalhos.length > 0) req.headers(cabecalhos);
        if (json != null) {
            req.header("Content-Type", "application/json").method(metodo, BodyPublishers.ofString(json));
        } else {
            req.method(metodo, BodyPublishers.noBody());
        }

        HttpResponse<String> resposta = http.send(req.build(), BodyHandlers.ofString());
        System.out.printf("  %-6s %-36s -> %d%n", metodo, caminho, resposta.statusCode());
        if (mostrarCorpo && !resposta.body().isBlank()) {
            System.out.println("    JSON: " + resposta.body());
        }
        return resposta;
    }

    static int extrairId(String json) {
        Matcher m = Pattern.compile("\"id\"\\s*:\\s*(\\d+)").matcher(json);
        if (!m.find()) throw new IllegalStateException("Resposta sem id: " + json);
        return Integer.parseInt(m.group(1));
    }

    static void secao(String texto) {
        System.out.println("\n=== " + texto + " ===");
    }
}
