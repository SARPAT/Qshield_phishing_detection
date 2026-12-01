package com.qshield.backend.inference;

import com.fasterxml.jackson.annotation.JsonInclude;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import java.util.List;

/** Mirrors ComposeRequest in docs/api/openapi.yaml. Null fields are omitted on the wire. */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record ComposeRequest(
        String subject,
        String sender,
        @NotNull String bodyText,
        @Valid List<Image> images) {

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record Image(String filename, String contentType, @NotNull String dataBase64) {
    }

    public List<Image> imagesOrEmpty() {
        return images == null ? List.of() : images;
    }
}
