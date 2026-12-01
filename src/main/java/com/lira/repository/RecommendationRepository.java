package com.lira.repository;

import com.lira.entity.Recommendation;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
import java.util.UUID;

public interface RecommendationRepository extends JpaRepository<Recommendation, UUID> {
    Optional<Recommendation> findTopByStudentIdOrderByGeneratedAtDesc(UUID studentId);
}
