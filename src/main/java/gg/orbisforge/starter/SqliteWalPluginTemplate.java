package gg.orbisforge.starter;

import com.hypixel.hytale.server.core.plugin.JavaPlugin;
import com.hypixel.hytale.server.core.plugin.JavaPluginInit;

import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.regex.Pattern;

/**
 * Reference Hytale Java 25 (class v69.0) plugin skeleton demonstrating:
 * 1. Crash-rollback-safe external SQLite WAL initialization (synchronous=FULL)
 * 2. Native org.sqlite JNI loading without org.slf4j classloader collisions
 * 3. Strict Tebex username placeholder validation prior to console reward dispatch
 *
 * Need a complete 50-tier Dual-Track BattlePass, 36 rotating Hytale quests, Custom .ui page,
 * and offline Tebex VIP/chargeback queue out of the box?
 * -> https://gusikows5.github.io/orbisforge/#buy-battlepass_1599
 */
public final class SqliteWalPluginTemplate extends JavaPlugin {

    private static final Pattern SAFE_PLAYER_NAME = Pattern.compile("^[A-Za-z0-9_]{2,24}$");
    private Path dbPath;

    public SqliteWalPluginTemplate(JavaPluginInit init) {
        super(init);
    }

    @Override
    protected void setup() {
        try {
            Class.forName("org.sqlite.JDBC");
            Path dataDir = getDataDirectory();
            Files.createDirectories(dataDir);
            this.dbPath = dataDir.resolve("starter_ledger.db");
            initializeWalSchema();
            getLogger().atInfo().log("[HytaleSqliteWalStarter] SQLite WAL ledger ready at %s", dbPath);
        } catch (Exception ex) {
            throw new IllegalStateException("Failed to initialize SQLite WAL ledger", ex);
        }
    }

    private void initializeWalSchema() throws SQLException {
        try (Connection conn = openConnection(); Statement st = conn.createStatement()) {
            st.execute("PRAGMA journal_mode=WAL;");
            st.execute("PRAGMA synchronous=FULL;");
            st.execute("PRAGMA foreign_keys=ON;");
            st.execute("PRAGMA busy_timeout=5000;");
            st.execute("""
                CREATE TABLE IF NOT EXISTS reward_claim_ledger (
                    claim_id TEXT PRIMARY KEY,
                    player_uuid TEXT NOT NULL,
                    reward_key TEXT NOT NULL,
                    claimed_at_epoch_ms INTEGER NOT NULL,
                    UNIQUE(player_uuid, reward_key)
                );
                """);
        }
    }

    public Connection openConnection() throws SQLException {
        return DriverManager.getConnection("jdbc:sqlite:" + dbPath.toAbsolutePath());
    }

    public static String sanitizePlayerPlaceholder(String rawUsername) {
        if (rawUsername == null || !SAFE_PLAYER_NAME.matcher(rawUsername).matches()) {
            throw new IllegalArgumentException("Rejected unsafe Tebex/console username placeholder: " + rawUsername);
        }
        return rawUsername;
    }
}
