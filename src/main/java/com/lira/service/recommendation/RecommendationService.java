package com.lira.service.recommendation;

import com.lira.audit.AuditService;
import com.lira.entity.*;
import com.lira.repository.CourseRepository;
import com.lira.repository.CutoffDatasetRepository;
import com.lira.repository.CutoffRecordRepository;
import com.lira.repository.RecommendationRepository;
import com.lira.service.StudentService;
import com.lira.service.assessment.AssessmentService;
import com.lira.strategy.RecommendationStrategy;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class RecommendationService {

    private final StudentService studentService;
    private final AssessmentService assessmentService;
    private final CourseRepository courseRepository;
    private final CutoffRecordRepository cutoffRecordRepository;
    private final CutoffDatasetRepository cutoffDatasetRepository;
    private final RecommendationRepository recommendationRepository;
    private final RecommendationStrategy recommendationStrategy;
    private final AuditService auditService;
    private final String rulesetVersion;

    public RecommendationService(StudentService studentService,
                                 AssessmentService assessmentService,
                                 CourseRepository courseRepository,
                                 CutoffRecordRepository cutoffRecordRepository,
                                 CutoffDatasetRepository cutoffDatasetRepository,
                                 RecommendationRepository recommendationRepository,
                                 RecommendationStrategy recommendationStrategy,
                                 AuditService auditService,
                                 @Value("${lira.recommendation.ruleset-version:2026.1.0}") String rulesetVersion) {
        this.studentService = studentService;
        this.assessmentService = assessmentService;
        this.courseRepository = courseRepository;
        this.cutoffRecordRepository = cutoffRecordRepository;
        this.cutoffDatasetRepository = cutoffDatasetRepository;
        this.recommendationRepository = recommendationRepository;
        this.recommendationStrategy = recommendationStrategy;
        this.auditService = auditService;
        this.rulesetVersion = rulesetVersion;
    }

    @Transactional
    public Recommendation generateForStudent(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        List<AcademicRecord> academicRecords = studentService.getAcademicRecords(student);
        AssessmentResult latestAssessment = assessmentService.getLatestResult(email);
        List<Course> courses = courseRepository.findAll();
        List<CutoffRecord> activeCutoffs = cutoffRecordRepository.findByDatasetActiveTrueOrderByCutoffYearDesc();
        String datasetVersion = cutoffDatasetRepository.findTopByActiveTrueOrderByImportedAtDesc()
                .map(CutoffDataset::getVersionLabel)
                .orElse("NONE");

        Recommendation recommendation = recommendationStrategy.generate(
                student, academicRecords, latestAssessment, courses, activeCutoffs, rulesetVersion, datasetVersion);
        Recommendation saved = recommendationRepository.save(recommendation);

        auditService.record(email, "STUDENT", "GENERATE_RECOMMENDATIONS", "Recommendation",
                saved.getId().toString(), "Ruleset " + rulesetVersion + ", items=" + saved.getItems().size());
        return saved;
    }

    @Transactional(readOnly = true)
    public Recommendation getLatestRecommendation(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        return recommendationRepository.findTopByStudentIdOrderByGeneratedAtDesc(student.getId()).orElse(null);
    }
}
