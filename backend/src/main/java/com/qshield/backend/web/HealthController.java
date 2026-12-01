package com.qshield.backend.web;

import com.fasterxml.jackson.databind.JsonNode;
import com.qshield.backend.inference.InferenceClient;
import com.qshield.backend.inference.InferenceException;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HealthController {

    private final InferenceClient inference;

    public HealthController(InferenceClient inference) {
        this.inference = inference;
    }

    /** Always 200 so the dashboard can show which part is down; {@code status} says DEGRADED if the sidecar is. */
    @GetMapping("/api/health")
    public Map<String, Object> health() {
        Map<String, Object> out = new LinkedHashMap<>();
        try {
            JsonNode h = inference.health();
            out.put("status", "UP");
            out.put("inference", h);
        } catch (InferenceException e) {
            out.put("status", "DEGRADED");
            out.put("inference", Map.of("status", "down", "error", e.getMessage(), "components", Map.of()));
        }
        return out;
    }
}
