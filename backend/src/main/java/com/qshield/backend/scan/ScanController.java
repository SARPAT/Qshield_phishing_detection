package com.qshield.backend.scan;

import com.qshield.backend.inference.ComposeRequest;
import com.qshield.backend.scan.ScanDtos.ScanDetail;
import com.qshield.backend.scan.ScanDtos.ScanPage;
import com.qshield.backend.scan.ScanDtos.Stats;
import jakarta.validation.Valid;
import java.io.IOException;
import java.net.URI;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
public class ScanController {

    private final ScanService service;

    public ScanController(ScanService service) {
        this.service = service;
    }

    @PostMapping(path = "/scans", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<ScanDetail> upload(@RequestPart("eml") MultipartFile eml) throws IOException {
        if (eml.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "empty .eml");
        }
        return created(service.scanEml(eml.getBytes(), eml.getOriginalFilename(), ScanSource.UPLOAD, null));
    }

    @PostMapping(path = "/scans", consumes = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<ScanDetail> compose(@Valid @RequestBody ComposeRequest req) {
        return created(service.scanCompose(req));
    }

    @GetMapping("/scans")
    public ScanPage list(@RequestParam(defaultValue = "0") int page,
                         @RequestParam(defaultValue = "20") int size,
                         @RequestParam(required = false) String verdict) {
        if (verdict != null && !verdict.isBlank() && !verdict.equals("phishing") && !verdict.equals("legitimate")) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "verdict must be phishing or legitimate");
        }
        return service.list(page, size, verdict);
    }

    @GetMapping("/scans/{id}")
    public ScanDetail get(@PathVariable UUID id) {
        return service.get(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "scan not found"));
    }

    @GetMapping("/scans/{id}/images/{index}")
    public ResponseEntity<byte[]> image(@PathVariable UUID id, @PathVariable int index) {
        var img = service.image(id, index)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "image not found"));
        return ResponseEntity.ok().contentType(safeImageType(img.getContentType()))
                .header("Cache-Control", "private, max-age=86400")
                .header("X-Content-Type-Options", "nosniff")
                .header("Content-Security-Policy", "default-src 'none'; sandbox")
                .body(img.getData());
    }

    @GetMapping("/stats")
    public Stats stats() {
        return service.stats();
    }

    /** Only raster image types are served inline; anything else (e.g. SVG with script) is a download. */
    static MediaType safeImageType(String contentType) {
        try {
            MediaType t = MediaType.parseMediaType(contentType);
            if (t.getType().equals("image") && !t.getSubtype().contains("svg")) {
                return new MediaType(t.getType(), t.getSubtype());
            }
        } catch (RuntimeException ignored) {
            // fall through
        }
        return MediaType.APPLICATION_OCTET_STREAM;
    }

    static ResponseEntity<ScanDetail> created(ScanDetail d) {
        return ResponseEntity.created(URI.create("/api/scans/" + d.id())).body(d);
    }
}
