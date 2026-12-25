import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.util.concurrent.Executors;

/** Smallest useful service: /health, /, and a clean stop. Build: javac App.java && jar cfe app.jar App App*.class */
public class App {
    public static void main(String[] args) throws Exception {
        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "8080"));
        HttpServer s = HttpServer.create(new InetSocketAddress(System.getenv().getOrDefault("BIND", "127.0.0.1"), port), 100);
        var pool = Executors.newVirtualThreadPerTaskExecutor();
        s.setExecutor(pool);
        s.createContext("/", x -> {
            try { if (x.getRequestURI().getPath().equals("/slow")) Thread.sleep(1500); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
            byte[] b = "{\"runtime\":\"java\",\"status\":\"ok\"}\n".getBytes();
            x.getResponseHeaders().set("Content-Type", "application/json");
            x.sendResponseHeaders(200, b.length); x.getResponseBody().write(b); x.close();
        });
        Runtime.getRuntime().addShutdownHook(new Thread(() -> { s.stop(5); pool.close(); System.out.println("stopped cleanly"); }));
        s.start(); System.out.println("started on port " + port);
    }
}
