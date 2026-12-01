package com.qshield.backend.scan;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.qshield.backend.inference.ComposeRequest;
import com.qshield.backend.inference.InferenceClient;
import com.qshield.backend.inference.InferenceException;
import com.qshield.backend.inference.InferenceClient.EmailImage;
import com.qshield.backend.scan.ScanDtos.DayCount;
import com.qshield.backend.scan.ScanDtos.ScanDetail;
import com.qshield.backend.scan.ScanDtos.ScanPage;
import com.qshield.backend.scan.ScanDtos.ScanSummary;
import com.qshield.backend.scan.ScanDtos.Stats;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ScanService {

    private static final Logger log = LoggerFactory.getLogger(ScanService.class);

    static final int STATS_DAYS = 30;

    private final InferenceClient inference;
    private final ScanRepository scans;
    private final ScanImageRepository images;
    private final ObjectMapper json;

    public ScanService(InferenceClient inference, ScanRepository scans, ScanImageRepository images, ObjectMapper json) {
        this.inference = inference;
        this.scans = scans;
        this.images = images;
        this.json = json;
    }

    // ------------------------------------------------------------------ create
    @Transactional
    public ScanDetail scanEml(byte[] eml, String filename, ScanSource source, String sampleName) {
        JsonNode resp = inference.analyzeEml(eml, filename);
        List<EmailImage> imgs;
        try {
            imgs = inference.extractImages(eml, filename);
        } catch (InferenceException e) {
            log.warn("scan stored without images: {}", e.getMessage());
            imgs = List.of();
        }
        Scan scan = persist(resp, source, imgs);
        scan.setSampleName(sampleName);
        return toDetail(scan);
    }

    @Transactional
    public ScanDetail scanCompose(ComposeRequest req) {
        List<EmailImage> imgs = new ArrayList<>();
        for (var im : req.imagesOrEmpty()) {
            String data = im.dataBase64();
            int comma = data.indexOf(',');
            if (data.startsWith("data:") && comma > 0) {
                data = data.substring(comma + 1);
            }
            try {
                imgs.add(new EmailImage(im.filename() != null ? im.filename() : "image" + imgs.size(),
                        im.contentType() != null ? im.contentType() : "image/png",
                        Base64.getMimeDecoder().decode(data)));
            } catch (IllegalArgumentException e) {
                throw new InferenceException(HttpStatus.BAD_REQUEST, "image " + imgs.size() + " is not valid base64", e);
            }
        }
        JsonNode resp = inference.analyzeCompose(req);
        return toDetail(persist(resp, ScanSource.COMPOSE, imgs));
    }

    private Scan persist(JsonNode resp, ScanSource source, List<EmailImage> imgs) {
        JsonNode email = resp.path("email");
        JsonNode results = resp.path("results");
        JsonNode c4 = results.path("C4");
        JsonNode c1 = results.path("C1");
        if (!c4.isObject() || !c1.isObject()) {
            throw new InferenceException(HttpStatus.BAD_GATEWAY, "inference response is missing C1/C4 results", null);
        }
        Scan scan = new Scan(source, email.path("subject").asText(""), email.path("sender").asText(""),
                c4.path("verdict").asText("legitimate"), c4.path("score").asDouble(0.0),
                c1.path("verdict").asText("legitimate"), write(email), write(results));
        for (int i = 0; i < imgs.size(); i++) {
            var im = imgs.get(i);
            scan.addImage(i, im.filename(), im.contentType(), im.data());
        }
        return scans.save(scan);
    }

    // ------------------------------------------------------------------ read
    @Transactional(readOnly = true)
    public ScanPage list(int page, int size, String verdict) {
        var pageable = PageRequest.of(Math.max(page, 0), Math.min(Math.max(size, 1), 200),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        var p = verdict == null || verdict.isBlank() ? scans.findAll(pageable) : scans.findByVerdict(verdict, pageable);
        return new ScanPage(p.map(ScanSummary::of).getContent(), p.getTotalElements(), p.getNumber(), p.getSize());
    }

    @Transactional(readOnly = true)
    public Optional<ScanDetail> get(UUID id) {
        return scans.findById(id).map(this::toDetail);
    }

    @Transactional(readOnly = true)
    public Optional<ScanImage> image(UUID id, int index) {
        return images.findImage(id, index).map(i -> {
            i.getData(); // initialise lazy column inside the transaction
            return i;
        });
    }

    @Transactional(readOnly = true)
    public Stats stats() {
        long phishing = scans.countByVerdict("phishing");
        long legit = scans.countByVerdict("legitimate");
        long rescued = scans.countByVerdictAndTextOnlyVerdict("phishing", "legitimate");
        ZoneId zone = ZoneId.systemDefault();
        LocalDate today = LocalDate.now(zone);
        Instant since = today.minusDays(STATS_DAYS - 1).atStartOfDay(zone).toInstant();
        Map<LocalDate, long[]> days = new TreeMap<>();
        for (var row : scans.findDayRowsSince(since)) {
            var counts = days.computeIfAbsent(LocalDate.ofInstant(row.getCreatedAt(), zone), d -> new long[2]);
            counts["phishing".equals(row.getVerdict()) ? 0 : 1]++;
        }
        List<DayCount> byDay = days.entrySet().stream()
                .map(e -> new DayCount(e.getKey(), e.getValue()[0], e.getValue()[1])).toList();
        return new Stats(scans.count(), phishing, legit, rescued, byDay);
    }

    // ------------------------------------------------------------------ mapping
    private ScanDetail toDetail(Scan s) {
        return new ScanDetail(s.getId(), s.getCreatedAt().truncatedTo(ChronoUnit.MILLIS), s.getSource(),
                s.getSubject(), s.getSender(), s.getVerdict(), s.getScore(), s.getTextOnlyVerdict(),
                read(s.getEmailJson()), read(s.getResultsJson()));
    }

    private String write(JsonNode n) {
        try {
            return json.writeValueAsString(n);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }

    private JsonNode read(String s) {
        try {
            return json.readTree(s);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("corrupt scan JSON", e);
        }
    }
}
