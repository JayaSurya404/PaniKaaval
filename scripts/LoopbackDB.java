import software.amazon.dynamodb.services.local.main.ServerRunner;
import org.eclipse.jetty.server.Server;
import org.eclipse.jetty.server.ServerConnector;

// DynamoDB Local 3.3.2 has no bind-address CLI option. Restrict every
// Jetty connector before start. Fail closed if that integration changes.
class LoopbackDB {
    public static void main(String[] args) throws Exception {
        var database = ServerRunner.createServerFromCommandLineArgs(args);
        var field = database.getClass().getDeclaredField("server");
        field.setAccessible(true);
        var server = (Server) field.get(database);
        var connectors = server.getConnectors();
        if (connectors.length == 0) throw new IllegalStateException("Missing DB connector");
        for (var connector : connectors) {
            ((ServerConnector) connector).setHost("127.0.0.1");
        }
        database.start();
        database.join();
    }
}
