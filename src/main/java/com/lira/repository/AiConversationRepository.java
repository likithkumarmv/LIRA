package com.lira.repository;

import com.lira.entity.AiConversation;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;
import java.util.UUID;

public interface AiConversationRepository extends JpaRepository<AiConversation, UUID> {
    Optional<AiConversation> findTopByStudentIdOrderByCreatedAtDesc(UUID studentId);
}
