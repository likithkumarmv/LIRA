package com.lira.repository;

import com.lira.entity.CutoffDataset;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
import java.util.UUID;

public interface CutoffDatasetRepository extends JpaRepository<CutoffDataset, UUID> {
    Optional<CutoffDataset> findByVersionLabel(String versionLabel);
    Optional<CutoffDataset> findTopByActiveTrueOrderByImportedAtDesc();
}
