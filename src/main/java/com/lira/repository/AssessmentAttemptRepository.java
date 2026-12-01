package com.lira.repository;

import com.lira.entity.AssessmentAttempt;
import com.lira.enums.AttemptStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface AssessmentAttemptRepository extends JpaRepository<AssessmentAttempt, UUID> {
    List<AssessmentAttempt> findByStudentIdOrderByStartedAtDesc(UUID studentId);
    Optional<AssessmentAttempt> findByIdempotencyKey(String idempotencyKey);
    List<AssessmentAttempt> findByStudentIdAndStatusOrderBySubmittedAtDesc(UUID studentId, AttemptStatus status);
}
