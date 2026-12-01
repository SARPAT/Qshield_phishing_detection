package com.qshield.backend.scan;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

/** JSON shapes of the /api paths (see docs/api/openapi.yaml). */
public final class ScanDtos {

    private ScanDtos() {
    }

    public record ScanSummary(UUID id, Instant createdAt, ScanSource source, String subject, String sender,
                              String verdict, double score, String textOnlyVerdict) {
        static ScanSummary of(Scan s) {
            return new ScanSummary(s.getId(), s.getCreatedAt(), s.getSource(), s.getSubject(), s.getSender(),
                    s.getVerdict(), s.getScore(), s.getTextOnlyVerdict());
        }
    }

    public record ScanDetail(UUID id, Instant createdAt, ScanSource source, String subject, String sender,
                             String verdict, double score, String textOnlyVerdict,
                             JsonNode email, JsonNode results) {
    }

    public record ScanPage(List<ScanSummary> items, long total, int page, int size) {
    }

    public record DayCount(LocalDate day, long phishing, long legitimate) {
    }

    public record Stats(long totalScans, long phishing, long legitimate, long rescuedByVisual,
                        List<DayCount> byDay) {
    }
}
