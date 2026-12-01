package com.qshield.backend.scan;

import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface ScanImageRepository extends JpaRepository<ScanImage, Long> {

    @Query("select i from ScanImage i where i.scan.id = :scanId and i.imageIndex = :index")
    Optional<ScanImage> findImage(UUID scanId, int index);
}
