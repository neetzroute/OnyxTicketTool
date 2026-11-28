package dev.onyx.whitelist;

import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.serializer.legacy.LegacyComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;

import java.util.Collections;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;

public class WhitelistManager {

    private final Onyx plugin;
    private final Set<String> whitelistedPlayers = ConcurrentHashMap.newKeySet();
    private boolean caseInsensitive = true;

    public WhitelistManager(Onyx plugin) {
        this.plugin = plugin;
    }

    public void setCaseInsensitive(boolean caseInsensitive) {
        this.caseInsensitive = caseInsensitive;
    }

    public boolean isWhitelisted(String nickname) {
        if (nickname == null) return false;
        if (caseInsensitive) {
            String lower = nickname.toLowerCase();
            for (String nick : whitelistedPlayers) {
                if (nick.equalsIgnoreCase(lower)) {
                    return true;
                }
            }
            return false;
        } else {
            return whitelistedPlayers.contains(nickname);
        }
    }

    public void addToCache(String nickname) {
        if (nickname != null) {
            whitelistedPlayers.add(nickname);
        }
    }

    public Set<String> getWhitelistedPlayers() {
        return Collections.unmodifiableSet(whitelistedPlayers);
    }

    public CompletableFuture<Integer> syncFromSupabase() {
        SupabaseClient client = plugin.getSupabaseClient();
        if (client == null || client.isUnconfigured()) {
            return CompletableFuture.completedFuture(whitelistedPlayers.size());
        }

        return client.fetchActiveWhitelistedNicknames().thenApply(activeNicks -> {
            whitelistedPlayers.clear();
            whitelistedPlayers.addAll(activeNicks);

            if (plugin.isDebug()) {
                plugin.getLogger().info("Синхронизировано " + activeNicks.size() + " игроков из Supabase.");
            }

            checkAndKickOnlinePlayers();

            return activeNicks.size();
        });
    }

    public void checkAndKickOnlinePlayers() {
        Component kickReason = colorize(plugin.getMessage("kick-revoked"));

        for (Player player : Bukkit.getOnlinePlayers()) {
            if (!isWhitelisted(player.getName())) {
                if (player.hasPermission("onyx.whitelist.bypass")) {
                    continue;
                }

                Bukkit.getScheduler().runTask(plugin, () -> {
                    if (player.isOnline()) {
                        player.kick(kickReason);
                        plugin.getLogger().info("Игрок " + player.getName() + " кикнут: потерял вайтлист в Discord/Supabase.");
                    }
                });
            }
        }
    }

    public static Component colorize(String text) {
        if (text == null) return Component.empty();
        String formatted = text.replace("§", "&");
        return LegacyComponentSerializer.legacyAmpersand().deserialize(formatted);
    }
}
