package dev.onyx.whitelist;

import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Collections;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.logging.Logger;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class SupabaseClient {

    private final String baseUrl;
    private final String apiKey;
    private final String table;
    private final Logger logger;
    private final HttpClient httpClient;

    private static final Pattern NICKNAME_PATTERN = Pattern.compile("\"nickname\"\\s*:\\s*\"([^\"]+)\"");

    public SupabaseClient(String url, String apiKey, String table, Logger logger) {
        this.baseUrl = url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
        this.apiKey = apiKey;
        this.table = table;
        this.logger = logger;
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(5))
                .build();
    }

    public CompletableFuture<Set<String>> fetchActiveWhitelistedNicknames() {
        if (isUnconfigured()) {
            return CompletableFuture.completedFuture(Collections.emptySet());
        }

        String endpoint = baseUrl + "/rest/v1/" + table + "?select=nickname&is_active=eq.true";

        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(endpoint))
                .header("apikey", apiKey)
                .header("Authorization", "Bearer " + apiKey)
                .header("Accept", "application/json")
                .timeout(Duration.ofSeconds(8))
                .GET()
                .build();

        return httpClient.sendAsync(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
                .thenApply(response -> {
                    if (response.statusCode() >= 200 && response.statusCode() < 300) {
                        return parseNicknamesFromJson(response.body());
                    } else {
                        logger.warning("Ошибка запроса к Supabase (HTTP " + response.statusCode() + "): " + response.body());
                        return Collections.<String>emptySet();
                    }
                })
                .exceptionally(ex -> {
                    logger.severe("Не удалось подключиться к Supabase: " + ex.getMessage());
                    return Collections.<String>emptySet();
                });
    }

    public CompletableFuture<Boolean> checkSingleNickname(String nickname) {
        if (isUnconfigured()) {
            return CompletableFuture.completedFuture(false);
        }

        try {
            String encodedNick = URLEncoder.encode(nickname, StandardCharsets.UTF_8);
            String endpoint = baseUrl + "/rest/v1/" + table + "?nickname=ilike." + encodedNick + "&is_active=eq.true&select=nickname&limit=1";

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(endpoint))
                    .header("apikey", apiKey)
                    .header("Authorization", "Bearer " + apiKey)
                    .header("Accept", "application/json")
                    .timeout(Duration.ofSeconds(4))
                    .GET()
                    .build();

            return httpClient.sendAsync(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8))
                    .thenApply(response -> {
                        if (response.statusCode() >= 200 && response.statusCode() < 300) {
                            Set<String> found = parseNicknamesFromJson(response.body());
                            return !found.isEmpty();
                        }
                        return false;
                    })
                    .exceptionally(ex -> {
                        logger.warning("Ошибка быстрой проверки ника " + nickname + " в Supabase: " + ex.getMessage());
                        return false;
                    });
        } catch (Exception e) {
            return CompletableFuture.completedFuture(false);
        }
    }

    private Set<String> parseNicknamesFromJson(String json) {
        Set<String> nicknames = new HashSet<>();
        if (json == null || json.trim().isEmpty() || "[]".equals(json.trim())) {
            return nicknames;
        }

        Matcher matcher = NICKNAME_PATTERN.matcher(json);
        while (matcher.find()) {
            String nick = matcher.group(1);
            if (nick != null && !nick.trim().isEmpty()) {
                nicknames.add(nick.trim());
            }
        }
        return nicknames;
    }

    public boolean isUnconfigured() {
        return baseUrl == null || baseUrl.isEmpty() || baseUrl.contains("your-project-id")
                || apiKey == null || apiKey.isEmpty() || apiKey.contains("your-supabase");
    }
}
