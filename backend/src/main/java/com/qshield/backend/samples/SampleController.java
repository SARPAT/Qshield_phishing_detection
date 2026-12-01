package com.qshield.backend.samples;

import com.fasterxml.jackson.databind.JsonNode;
import com.qshield.backend.scan.ScanDtos.ScanDetail;
import com.qshield.backend.scan.ScanService;
import com.qshield.backend.scan.ScanSource;
import java.net.URI;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/samples")
public class SampleController {

    private final SampleService samples;
    private final ScanService scans;

    public SampleController(SampleService samples, ScanService scans) {
        this.samples = samples;
        this.scans = scans;
    }

    @GetMapping
    public List<JsonNode> list() {
        return samples.list();
    }

    @PostMapping("/{name}/scan")
    public ResponseEntity<ScanDetail> scan(@PathVariable String name) {
        byte[] eml = samples.read(name)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "unknown sample: " + name));
        ScanDetail d = scans.scanEml(eml, name, ScanSource.SAMPLE, name);
        return ResponseEntity.created(URI.create("/api/scans/" + d.id())).body(d);
    }
}
