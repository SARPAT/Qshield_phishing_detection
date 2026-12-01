package com.qshield.backend.inference;

import org.springframework.http.HttpStatus;

/** The sidecar rejected the input (4xx) or could not be reached / failed (5xx). */
public class InferenceException extends RuntimeException {
    private final HttpStatus status;

    public InferenceException(HttpStatus status, String message, Throwable cause) {
        super(message, cause);
        this.status = status;
    }

    public HttpStatus status() {
        return status;
    }
}
