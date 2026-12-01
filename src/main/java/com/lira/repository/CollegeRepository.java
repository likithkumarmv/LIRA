package com.lira.repository;

import com.lira.entity.College;
import com.lira.enums.InstitutionType;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface CollegeRepository extends JpaRepository<College, UUID> {
    Optional<College> findByCodeIgnoreCase(String code);
    List<College> findByStateIgnoreCase(String state);
    List<College> findByInstitutionType(InstitutionType institutionType);
}
