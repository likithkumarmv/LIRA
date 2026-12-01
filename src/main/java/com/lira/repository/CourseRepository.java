package com.lira.repository;

import com.lira.entity.Course;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface CourseRepository extends JpaRepository<Course, UUID> {
    Optional<Course> findByCollegeCodeIgnoreCaseAndCodeIgnoreCase(String collegeCode, String code);
    List<Course> findByDomainCodeIgnoreCase(String domainCode);
    List<Course> findByAdmissionRouteIgnoreCase(String admissionRoute);
}
