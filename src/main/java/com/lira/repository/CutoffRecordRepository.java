package com.lira.repository;

import com.lira.entity.CutoffRecord;
import com.lira.enums.ScoreType;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.UUID;

public interface CutoffRecordRepository extends JpaRepository<CutoffRecord, UUID> {
    List<CutoffRecord> findByCourseIdAndCategoryQuotaIgnoreCaseAndScoreTypeOrderByCutoffYearDesc(
            UUID courseId, String categoryQuota, ScoreType scoreType);

    List<CutoffRecord> findByDatasetActiveTrueOrderByCutoffYearDesc();
}
