package com.lira.repository;

import com.lira.entity.RegistrationApplication;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface RegistrationApplicationRepository extends JpaRepository<RegistrationApplication, UUID> {
    List<RegistrationApplication> findByStudentIdOrderByUpdatedAtDesc(UUID studentId);
    Optional<RegistrationApplication> findByIdAndStudentId(UUID id, UUID studentId);
}
