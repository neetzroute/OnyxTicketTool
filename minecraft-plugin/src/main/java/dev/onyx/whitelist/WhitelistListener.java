package dev.onyx.whitelist;

import net.kyori.adventure.text.Component;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.AsyncPlayerPreLoginEvent;

import java.util.concurrent.TimeUnit;

public class WhitelistListener implements Listener {

    private final Onyx plugin;

    public WhitelistListener(Onyx plugin) {
        this.plugin = plugin;
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onAsyncPlayerPreLogin(AsyncPlayerPreLoginEvent event) {
        if (event.getLoginResult() != AsyncPlayerPreLoginEvent.Result.ALLOWED) {
            return;
        }

        String nickname = event.getName();
        WhitelistManager manager = plugin.getWhitelistManager();

        if (manager.isWhitelisted(nickname)) {
            event.allow();
            return;
        }

        SupabaseClient client = plugin.getSupabaseClient();
        if (client != null && !client.isUnconfigured()) {
            try {
                boolean whitelisted = client.checkSingleNickname(nickname).get(2, TimeUnit.SECONDS);
                if (whitelisted) {
                    manager.addToCache(nickname);
                    event.allow();
                    return;
                }
            } catch (Exception e) {
                if (plugin.isDebug()) {
                    plugin.getLogger().warning("Ошибка фоллбек проверки ника " + nickname + ": " + e.getMessage());
                }
            }
        }

        Component disallowMessage = WhitelistManager.colorize(plugin.getMessage("not-whitelisted"));
        event.disallow(AsyncPlayerPreLoginEvent.Result.KICK_WHITELIST, disallowMessage);

        plugin.getLogger().info("Вход отклонен для игрока " + nickname + " (нет в вайтлисте Onyx/Supabase).");
    }
}
