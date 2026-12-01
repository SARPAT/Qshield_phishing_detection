package com.qshield.backend.samples;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.qshield.backend.config.QShieldProperties;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/** Serves demo_samples/index.json and the .eml files it lists (produced by stream S3). */
@Service
public class SampleService {

    private static final Logger log = LoggerFactory.getLogger(SampleService.class);

    private final Path dir;
    private final ObjectMapper json;

    public SampleService(QShieldProperties props, ObjectMapper json) {
        this.dir = Path.of(props.samplesDir()).toAbsolutePath().normalize();
        this.json = json;
    }

    /** Index entries whose file exists, in index order. Re-read each call so new samples show up live. */
    public List<JsonNode> list() {
        Path index = dir.resolve("index.json");
        if (!Files.isRegularFile(index)) {
            log.warn("no demo sample index at {}", index);
            return List.of();
        }
        try {
            JsonNode arr = json.readTree(index.toFile());
            List<JsonNode> out = new ArrayList<>();
            if (arr.isArray()) {
                for (JsonNode n : arr) {
                    String name = n.path("name").asText("");
                    if (resolve(name).filter(Files::isRegularFile).isPresent()) {
                        out.add(n);
                    }
                }
            }
            return out;
        } catch (IOException e) {
            log.warn("unreadable demo sample index {}: {}", index, e.toString());
            return List.of();
        }
    }

    /** Raw bytes of a listed sample; empty if the name is not in the index. */
    public Optional<byte[]> read(String name) {
        boolean listed = list().stream().anyMatch(n -> name.equals(n.path("name").asText()));
        if (!listed) {
            return Optional.empty();
        }
        return resolve(name).flatMap(p -> {
            try {
                return Optional.of(Files.readAllBytes(p));
            } catch (IOException e) {
                return Optional.empty();
            }
        });
    }

    private Optional<Path> resolve(String name) {
        if (name == null || name.isBlank()) {
            return Optional.empty();
        }
        Path p = dir.resolve(name).normalize();
        return p.startsWith(dir) && !p.equals(dir) ? Optional.of(p) : Optional.empty();
    }
}
