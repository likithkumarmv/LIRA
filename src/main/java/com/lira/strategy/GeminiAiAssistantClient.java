package com.lira.strategy;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;
import java.util.Map;

@Service
public class GeminiAiAssistantClient implements AiAssistantClient {

    private final String apiKey;
    private final String model;
    private final String baseUrl;
    private final int timeoutSeconds;
    private final ObjectMapper objectMapper;
    private final HttpClient httpClient;

    public GeminiAiAssistantClient(
            @Value("${lira.gemini.api-key:}") String apiKey,
            @Value("${lira.gemini.model:gemini-2.5-flash}") String model,
            @Value("${lira.gemini.base-url:https://generativelanguage.googleapis.com/v1beta}") String baseUrl,
            @Value("${lira.gemini.timeout-seconds:15}") int timeoutSeconds,
            ObjectMapper objectMapper) {
        this.apiKey = apiKey;
        this.model = model;
        this.baseUrl = baseUrl;
        this.timeoutSeconds = timeoutSeconds;
        this.objectMapper = objectMapper;
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(Math.min(10, timeoutSeconds)))
                .build();
    }

    @Override
    public AiReply ask(String systemInstruction, String groundedContext, String userQuestion) {
        if (apiKey == null || apiKey.isBlank()) {
            return new AiReply(buildDeterministicFallback(groundedContext, userQuestion), true);
        }

        try {
            String fullPrompt = systemInstruction + "\n\nApproved LiRa Context:\n" + groundedContext
                    + "\n\nStudent Question:\n" + userQuestion;
            Map<String, Object> body = Map.of(
                    "contents", List.of(Map.of("parts", List.of(Map.of("text", fullPrompt))))
            );
            String json = objectMapper.writeValueAsString(body);
            URI uri = URI.create(baseUrl + "/models/" + model + ":generateContent?key=" + apiKey);

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(uri)
                    .timeout(Duration.ofSeconds(timeoutSeconds))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(json))
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() < 200 || response.statusCode() >= 300) {
                return new AiReply(buildDeterministicFallback(groundedContext, userQuestion), true);
            }

            JsonNode root = objectMapper.readTree(response.body());
            JsonNode textNode = root.path("candidates").path(0).path("content").path("parts").path(0).path("text");
            if (textNode.isMissingNode() || textNode.asText().isBlank()) {
                return new AiReply(buildDeterministicFallback(groundedContext, userQuestion), true);
            }
            return new AiReply(textNode.asText(), false);
        } catch (Exception e) {
            return new AiReply(buildDeterministicFallback(groundedContext, userQuestion), true);
        }
    }

    private String buildDeterministicFallback(String groundedContext, String userQuestion) {
        return "The live Gemini assistant is currently unavailable or not configured, so here is a verified summary from your LiRa records:\n\n"
                + groundedContext
                + "\n\nRegarding your question (\"" + userQuestion + "\"): Please review the Eligibility, Strength Alignment, and Historical Cutoff sections on your Recommendations page. "
                + "LiRa's deterministic ruleset remains fully active.";
    }
}
