package dev.onyx.whitelist;

import org.bukkit.Bukkit;
import org.bukkit.configuration.file.FileConfiguration;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

public final class Onyx extends JavaPlugin {

    private SupabaseClient supabaseClient;
    private WhitelistManager whitelistManager;
    private BukkitTask syncTask;
    private boolean debug = false;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        this.whitelistManager = new WhitelistManager(this);

        loadConfiguration();

        Bukkit.getPluginManager().registerEvents(new WhitelistListener(this), this);

        WhitelistCommand commandHandler = new WhitelistCommand(this);
        if (getCommand("onyx") != null) {
            getCommand("onyx").setExecutor(commandHandler);
            getCommand("onyx").setTabCompleter(commandHandler);
        }

        whitelistManager.syncFromSupabase().thenAccept(count -> {
            getLogger().info("Белый список Onyx успешно загружен из Supabase! (Активно: " + count + " игроков)");
        });

        getLogger().info("Onyx успешно активирован!");
    }

    @Override
    public void onDisable() {
        stopSyncTask();
        getLogger().info("Onyx отключен.");
    }

    public void reloadPluginConfiguration() {
        reloadConfig();
        loadConfiguration();
    }

    private void loadConfiguration() {
        FileConfiguration config = getConfig();

        String url = config.getString("supabase.url", "");
        String apiKey = config.getString("supabase.api-key", "");
        String table = config.getString("supabase.table", "whitelist");
        int syncIntervalSeconds = Math.max(5, config.getInt("supabase.sync-interval-seconds", 30));

        boolean caseInsensitive = config.getBoolean("settings.case-insensitive", true);
        this.debug = config.getBoolean("settings.debug", false);

        this.whitelistManager.setCaseInsensitive(caseInsensitive);
        this.supabaseClient = new SupabaseClient(url, apiKey, table, getLogger());

        if (supabaseClient.isUnconfigured()) {
            getLogger().warning("==================================================================");
            getLogger().warning(" ВНИМАНИЕ! В config.yml не указаны URL или API-ключ к Supabase!");
            getLogger().warning(" Заполните supabase.url и supabase.api-key для работы вайтлиста!");
            getLogger().warning("==================================================================");
        }

        startSyncTask(syncIntervalSeconds);
    }

    private void startSyncTask(int intervalSeconds) {
        stopSyncTask();

        long intervalTicks = intervalSeconds * 20L;
        syncTask = Bukkit.getScheduler().runTaskTimerAsynchronously(
                this,
                () -> whitelistManager.syncFromSupabase(),
                intervalTicks,
                intervalTicks
        );

        if (debug) {
            getLogger().info("Фоновая синхронизация с Supabase запущена (каждые " + intervalSeconds + " сек).");
        }
    }

    private void stopSyncTask() {
        if (syncTask != null) {
            syncTask.cancel();
            syncTask = null;
        }
    }

    public String getMessage(String key) {
        String msg = getConfig().getString("messages." + key);
        if (msg == null) {
            return key;
        }
        return msg;
    }

    public String getPrefixedMessage(String key) {
        String prefix = getMessage("prefix");
        return prefix + getMessage(key);
    }

    public SupabaseClient getSupabaseClient() {
        return supabaseClient;
    }

    public WhitelistManager getWhitelistManager() {
        return whitelistManager;
    }

    public boolean isDebug() {
        return debug;
    }
}
