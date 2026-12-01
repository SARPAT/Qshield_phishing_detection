package com.qshield.backend.scan;

import java.time.Instant;
import java.util.List;
import java.util.UUID;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface ScanRepository extends JpaRepository<Scan, UUID> {

    Page<Scan> findByVerdict(String verdict, Pageable pageable);

    long countByVerdict(String verdict);

    long countByVerdictAndTextOnlyVerdict(String verdict, String textOnlyVerdict);

    interface DayRow {
        Instant getCreatedAt();

        String getVerdict();
    }

    @Query("select s.createdAt as createdAt, s.verdict as verdict from Scan s where s.createdAt >= :since")
    List<DayRow> findDayRowsSince(Instant since);
}
