package com.lira.repository;

import com.lira.entity.AcademicRecord;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.UUID;

public interface AcademicRecordRepository extends JpaRepository<AcademicRecord, UUID> {
    List<AcademicRecord> findByStudentIdOrderByPassingYearDesc(UUID studentId);
}
