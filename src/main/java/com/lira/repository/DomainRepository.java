package com.lira.repository;

import com.lira.entity.Domain;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface DomainRepository extends JpaRepository<Domain, UUID> {
    Optional<Domain> findByCodeIgnoreCase(String code);
    List<Domain> findByActiveTrueOrderByNameAsc();
}
