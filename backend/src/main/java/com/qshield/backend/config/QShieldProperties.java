package com.qshield.backend.config;

import java.time.Duration;
import java.util.List;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

/** Settings under {@code qshield.*} in application.yml. */
@ConfigurationProperties(prefix = "qshield")
public record QShieldProperties(
        @DefaultValue("http://localhost:8001") String inferenceUrl,
        @DefaultValue("5s") Duration inferenceConnectTimeout,
        @DefaultValue("120s") Duration inferenceReadTimeout,
        @DefaultValue("../demo_samples") String samplesDir,
        @DefaultValue("http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000") List<String> corsOrigins) {
}
