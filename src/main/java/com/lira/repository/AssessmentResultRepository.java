package com.lira.repository;

import com.lira.entity.AssessmentResult;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
import java.util.UUID;

public interface AssessmentResultRepository extends JpaRepository<AssessmentResult, UUID> {
    Optional<AssessmentResult> findByAttemptId(UUID attemptId);
    Optional<AssessmentResult> findTopByAttemptStudentIdOrderByCalculatedAtDesc(UUID studentId);
}
