package com.qshield.backend.scan;

import com.fasterxml.jackson.annotation.JsonValue;

public enum ScanSource {
    UPLOAD, COMPOSE, SAMPLE;

    @JsonValue
    public String json() {
        return name().toLowerCase();
    }
}
