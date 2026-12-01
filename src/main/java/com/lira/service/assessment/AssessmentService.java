package com.lira.service.assessment;

import com.lira.audit.AuditService;
import com.lira.entity.*;
import com.lira.enums.AttemptStatus;
import com.lira.exception.AssessmentNotAvailableException;
import com.lira.exception.AssessmentSubmissionException;
import com.lira.repository.AssessmentAttemptRepository;
import com.lira.repository.AssessmentRepository;
import com.lira.repository.AssessmentResultRepository;
import com.lira.service.StudentService;
import com.lira.strategy.AssessmentScoringStrategy;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
public class AssessmentService {

    private final AssessmentRepository assessmentRepository;
    private final AssessmentAttemptRepository attemptRepository;
    private final AssessmentResultRepository resultRepository;
    private final StudentService studentService;
    private final AssessmentScoringStrategy scoringStrategy;
    private final AuditService auditService;

    public AssessmentService(AssessmentRepository assessmentRepository,
                             AssessmentAttemptRepository attemptRepository,
                             AssessmentResultRepository resultRepository,
                             StudentService studentService,
                             AssessmentScoringStrategy scoringStrategy,
                             AuditService auditService) {
        this.assessmentRepository = assessmentRepository;
        this.attemptRepository = attemptRepository;
        this.resultRepository = resultRepository;
        this.studentService = studentService;
        this.scoringStrategy = scoringStrategy;
        this.auditService = auditService;
    }

    @Transactional(readOnly = true)
    public List<Assessment> listActiveAssessments() {
        return assessmentRepository.findByActiveTrueOrderByCreatedAtDesc();
    }

    @Transactional
    public AssessmentAttempt startAttempt(String email, UUID assessmentId, String idempotencyKey) {
        if (idempotencyKey != null && !idempotencyKey.isBlank()) {
            var existing = attemptRepository.findByIdempotencyKey(idempotencyKey);
            if (existing.isPresent()) {
                return existing.get();
            }
        }
        StudentProfile student = studentService.getProfileByEmail(email);
        Assessment assessment = assessmentRepository.findById(assessmentId)
                .filter(Assessment::isActive)
                .orElseThrow(() -> new AssessmentNotAvailableException("Requested assessment is not available."));

        AssessmentAttempt attempt = new AssessmentAttempt(assessment, student, idempotencyKey);
        return attemptRepository.save(attempt);
    }

    @Transactional(readOnly = true)
    public AssessmentAttempt getAuthorizedAttempt(String email, UUID attemptId) {
        StudentProfile student = studentService.getProfileByEmail(email);
        AssessmentAttempt attempt = attemptRepository.findById(attemptId)
                .orElseThrow(() -> new AssessmentNotAvailableException("Assessment attempt not found."));
        if (!attempt.getStudent().getId().equals(student.getId())) {
            throw new AssessmentSubmissionException("You are not authorized to access this attempt.");
        }
        return attempt;
    }

    @Transactional
    public AssessmentResult submitAnswersAndScore(String email, UUID attemptId, Map<UUID, String> answersByQuestionId) {
        AssessmentAttempt attempt = getAuthorizedAttempt(email, attemptId);
        if (attempt.getStatus() == AttemptStatus.SUBMITTED) {
            return resultRepository.findByAttemptId(attempt.getId())
                    .orElseThrow(() -> new AssessmentSubmissionException("Attempt was already submitted."));
        }

        for (Question q : attempt.getAssessment().getQuestions()) {
            String selected = answersByQuestionId.get(q.getId());
            if (selected != null && !selected.isBlank()) {
                attempt.addOrUpdateAnswer(q, selected.trim().toUpperCase());
            }
        }

        attempt.markSubmitted();
        attemptRepository.save(attempt);

        AssessmentResult result = scoringStrategy.score(attempt);
        AssessmentResult saved = resultRepository.save(result);
        auditService.record(email, "STUDENT", "SUBMIT_ASSESSMENT", "AssessmentAttempt",
                attempt.getId().toString(), "Score: " + saved.getTotalScore() + "/" + saved.getMaxScore());
        return saved;
    }

    @Transactional(readOnly = true)
    public AssessmentResult getLatestResult(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        return resultRepository.findTopByAttemptStudentIdOrderByCalculatedAtDesc(student.getId()).orElse(null);
    }

    @Transactional(readOnly = true)
    public AssessmentResult getResultById(String email, UUID resultId) {
        StudentProfile student = studentService.getProfileByEmail(email);
        AssessmentResult result = resultRepository.findById(resultId)
                .orElseThrow(() -> new AssessmentNotAvailableException("Assessment result not found."));
        if (!result.getAttempt().getStudent().getId().equals(student.getId())) {
            throw new AssessmentSubmissionException("You are not authorized to view this result.");
        }
        return result;
    }
}
