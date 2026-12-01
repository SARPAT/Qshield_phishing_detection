package com.qshield.backend.scan;

import jakarta.persistence.CascadeType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Index;
import jakarta.persistence.OneToMany;
import jakarta.persistence.OrderBy;
import jakarta.persistence.Table;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * One scanned email: summary columns for history/stats, plus the email summary and all four
 * C1..C4 results stored as JSON text exactly as the sidecar returned them.
 */
@Entity
@Table(name = "scans", indexes = {
        @Index(name = "idx_scans_created", columnList = "createdAt"),
        @Index(name = "idx_scans_verdict", columnList = "verdict")})
public class Scan {

    @Id
    private UUID id;

    @Column(nullable = false)
    private Instant createdAt;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 16)
    private ScanSource source;

    @Column(length = 1000)
    private String subject;

    @Column(length = 500)
    private String sender;

    /** C4 verdict. */
    @Column(nullable = false, length = 16)
    private String verdict;

    /** C4 fused score. */
    private double score;

    /** C1 verdict. */
    @Column(nullable = false, length = 16)
    private String textOnlyVerdict;

    /** Optional sample file name when source = SAMPLE. */
    @Column(length = 255)
    private String sampleName;

    @JdbcTypeCode(SqlTypes.LONG32VARCHAR)
    @Column(nullable = false)
    private String emailJson;

    @JdbcTypeCode(SqlTypes.LONG32VARCHAR)
    @Column(nullable = false)
    private String resultsJson;

    @OneToMany(mappedBy = "scan", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("imageIndex ASC")
    private List<ScanImage> images = new ArrayList<>();

    protected Scan() {
    }

    public Scan(ScanSource source, String subject, String sender, String verdict, double score,
                String textOnlyVerdict, String emailJson, String resultsJson) {
        this.id = UUID.randomUUID();
        this.createdAt = Instant.now();
        this.source = source;
        this.subject = truncate(subject, 1000);
        this.sender = truncate(sender, 500);
        this.verdict = verdict;
        this.score = score;
        this.textOnlyVerdict = textOnlyVerdict;
        this.emailJson = emailJson;
        this.resultsJson = resultsJson;
    }

    private static String truncate(String s, int n) {
        return s == null || s.length() <= n ? s : s.substring(0, n);
    }

    public void addImage(int index, String filename, String contentType, byte[] data) {
        images.add(new ScanImage(this, index, filename, contentType, data));
    }

    public UUID getId() { return id; }
    public Instant getCreatedAt() { return createdAt; }
    public ScanSource getSource() { return source; }
    public String getSubject() { return subject; }
    public String getSender() { return sender; }
    public String getVerdict() { return verdict; }
    public double getScore() { return score; }
    public String getTextOnlyVerdict() { return textOnlyVerdict; }
    public String getSampleName() { return sampleName; }
    public void setSampleName(String sampleName) { this.sampleName = sampleName; }
    public String getEmailJson() { return emailJson; }
    public String getResultsJson() { return resultsJson; }
    public List<ScanImage> getImages() { return images; }
}
