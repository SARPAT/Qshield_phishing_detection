package com.qshield.backend.scan;

import jakarta.persistence.Basic;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/** Raw bytes of one image of a scanned email, in the same order the Python parser saw them. */
@Entity
@Table(name = "scan_images", uniqueConstraints = @UniqueConstraint(columnNames = {"scan_id", "imageIndex"}))
public class ScanImage {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "scan_id")
    private Scan scan;

    private int imageIndex;

    @Column(length = 255)
    private String filename;

    @Column(length = 100)
    private String contentType;

    /** bytea on PostgreSQL, binary varying on H2. */
    @Basic(fetch = FetchType.LAZY)
    @JdbcTypeCode(SqlTypes.LONG32VARBINARY)
    @Column(nullable = false)
    private byte[] data;

    protected ScanImage() {
    }

    ScanImage(Scan scan, int imageIndex, String filename, String contentType, byte[] data) {
        this.scan = scan;
        this.imageIndex = imageIndex;
        this.filename = filename;
        this.contentType = contentType;
        this.data = data;
    }

    public int getImageIndex() { return imageIndex; }
    public String getFilename() { return filename; }
    public String getContentType() { return contentType; }
    public byte[] getData() { return data; }
}
