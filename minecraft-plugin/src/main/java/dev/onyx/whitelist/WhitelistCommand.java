package dev.onyx.whitelist;

import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.command.TabCompleter;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Set;

public class WhitelistCommand implements CommandExecutor, TabCompleter {

    private final Onyx plugin;

    public WhitelistCommand(Onyx plugin) {
        this.plugin = plugin;
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!sender.hasPermission("onyx.whitelist.admin")) {
            sender.sendMessage(WhitelistManager.colorize(plugin.getPrefixedMessage("no-permission")));
            return true;
        }

        if (args.length == 0 || "help".equalsIgnoreCase(args[0])) {
            sender.sendMessage(WhitelistManager.colorize("&5=== Управление Onyx Whitelist ==="));
            sender.sendMessage(WhitelistManager.colorize("&d/" + label + " reload &7— Перезагрузить конфиг и синхронизировать вайтлист"));
            sender.sendMessage(WhitelistManager.colorize("&d/" + label + " list &7— Показать всех игроков в белом списке"));
            sender.sendMessage(WhitelistManager.colorize("&d/" + label + " check <ник> &7— Проверить наличие игрока в списке"));
            return true;
        }

        String sub = args[0].toLowerCase();

        switch (sub) {
            case "reload":
                sender.sendMessage(WhitelistManager.colorize(plugin.getPrefixedMessage("prefix") + "&eСинхронизация с Supabase..."));
                plugin.reloadPluginConfiguration();
                plugin.getWhitelistManager().syncFromSupabase().thenAccept(count -> {
                    String msg = plugin.getMessage("reload-success").replace("%count%", String.valueOf(count));
                    sender.sendMessage(WhitelistManager.colorize(plugin.getPrefixedMessage("prefix") + msg));
                }).exceptionally(ex -> {
                    sender.sendMessage(WhitelistManager.colorize(plugin.getPrefixedMessage("reload-failed")));
                    return null;
                });
                break;

            case "list":
                Set<String> players = plugin.getWhitelistManager().getWhitelistedPlayers();
                String header = plugin.getMessage("list-header").replace("%count%", String.valueOf(players.size()));
                sender.sendMessage(WhitelistManager.colorize(header));
                if (players.isEmpty()) {
                    sender.sendMessage(WhitelistManager.colorize("&7(Список пуст или еще не синхронизирован с Supabase)"));
                } else {
                    String playerList = String.join("&7, &f", players);
                    sender.sendMessage(WhitelistManager.colorize("&f" + playerList));
                }
                break;

            case "check":
                if (args.length < 2) {
                    sender.sendMessage(WhitelistManager.colorize("&cИспользование: /" + label + " check <ник>"));
                    return true;
                }
                String nick = args[1];
                boolean whitelisted = plugin.getWhitelistManager().isWhitelisted(nick);
                String resultMsg = whitelisted ? plugin.getMessage("check-whitelisted") : plugin.getMessage("check-not-whitelisted");
                sender.sendMessage(WhitelistManager.colorize(plugin.getPrefixedMessage("prefix") + resultMsg.replace("%player%", nick)));
                break;

            default:
                sender.sendMessage(WhitelistManager.colorize("&cНеизвестная подкоманда. Используйте &e/" + label + " help"));
                break;
        }

        return true;
    }

    @Override
    public List<String> onTabComplete(CommandSender sender, Command command, String alias, String[] args) {
        if (!sender.hasPermission("onyx.whitelist.admin")) {
            return Collections.emptyList();
        }

        if (args.length == 1) {
            List<String> subcommands = Arrays.asList("reload", "list", "check");
            List<String> matched = new ArrayList<>();
            for (String s : subcommands) {
                if (s.startsWith(args[0].toLowerCase())) {
                    matched.add(s);
                }
            }
            return matched;
        }

        return Collections.emptyList();
    }
}
