package com.qshield.backend.inference;

import com.fasterxml.jackson.databind.JsonNode;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.function.Supplier;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.HttpServerErrorException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/** Thin client for the FastAPI sidecar's /v1 paths. Responses are passed through as JSON trees. */
@Component
public class InferenceClient {

    private final RestClient http;

    public InferenceClient(RestClient inferenceRestClient) {
        this.http = inferenceRestClient;
    }

    public JsonNode health() {
        return call(() -> http.get().uri("/v1/health").retrieve().body(JsonNode.class));
    }

    public JsonNode analyzeEml(byte[] eml, String filename) {
        return call(() -> http.post().uri("/v1/analyze")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(emlPart(eml, filename))
                .retrieve().body(JsonNode.class));
    }

    /** One image of a parsed email, as the sidecar's parser saw it (index = image_index). */
    public record EmailImage(String filename, String contentType, byte[] data) {
    }

    /**
     * Images found by the sidecar's .eml parser, via the S4-internal {@code /v1/extract-images}
     * helper, so stored images line up with {@code image_index} in the results.
     */
    public List<EmailImage> extractImages(byte[] eml, String filename) {
        JsonNode body = call(() -> http.post().uri("/v1/extract-images")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(emlPart(eml, filename))
                .retrieve().body(JsonNode.class));
        List<EmailImage> out = new ArrayList<>();
        for (JsonNode n : body.path("images")) {
            out.add(new EmailImage(n.path("filename").asText("image" + out.size()),
                    n.path("contentType").asText("application/octet-stream"),
                    Base64.getDecoder().decode(n.path("dataBase64").asText(""))));
        }
        return out;
    }

    private static LinkedMultiValueMap<String, Object> emlPart(byte[] eml, String filename) {
        var parts = new LinkedMultiValueMap<String, Object>();
        parts.add("eml", new ByteArrayResource(eml) {
            @Override
            public String getFilename() {
                return filename == null || filename.isBlank() ? "email.eml" : filename;
            }
        });
        return parts;
    }

    public JsonNode analyzeCompose(ComposeRequest req) {
        return call(() -> http.post().uri("/v1/analyze")
                .contentType(MediaType.APPLICATION_JSON)
                .body(req)
                .retrieve().body(JsonNode.class));
    }

    private static JsonNode call(Supplier<JsonNode> s) {
        try {
            JsonNode body = s.get();
            if (body == null) {
                throw new InferenceException(HttpStatus.BAD_GATEWAY, "empty response from inference service", null);
            }
            return body;
        } catch (HttpClientErrorException e) {
            throw new InferenceException(HttpStatus.valueOf(e.getStatusCode().value()),
                    "inference service rejected the email: " + e.getResponseBodyAsString(), e);
        } catch (HttpServerErrorException e) {
            throw new InferenceException(HttpStatus.BAD_GATEWAY, "inference service error: " + e.getStatusText(), e);
        } catch (ResourceAccessException e) {
            throw new InferenceException(HttpStatus.SERVICE_UNAVAILABLE,
                    "inference service unreachable: " + e.getMessage(), e);
        }
    }
}
