package com.lira.controller;

import com.lira.dto.*;
import com.lira.entity.*;
import com.lira.enums.DocumentType;
import com.lira.repository.CollegeRepository;
import com.lira.repository.CourseRepository;
import com.lira.service.StudentService;
import com.lira.service.ai.AssistantService;
import com.lira.service.assessment.AssessmentService;
import com.lira.service.cutoff.CutoffService;
import com.lira.service.document.DocumentService;
import com.lira.service.recommendation.RecommendationService;
import com.lira.service.registration.RegistrationService;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1")
public class ApiV1Controller {

    private final StudentService studentService;
    private final DocumentService documentService;
    private final AssessmentService assessmentService;
    private final RecommendationService recommendationService;
    private final CutoffService cutoffService;
    private final RegistrationService registrationService;
    private final AssistantService assistantService;
    private final CourseRepository courseRepository;
    private final CollegeRepository collegeRepository;

    public ApiV1Controller(StudentService studentService,
                           DocumentService documentService,
                           AssessmentService assessmentService,
                           RecommendationService recommendationService,
                           CutoffService cutoffService,
                           RegistrationService registrationService,
                           AssistantService assistantService,
                           CourseRepository courseRepository,
                           CollegeRepository collegeRepository) {
        this.studentService = studentService;
        this.documentService = documentService;
        this.assessmentService = assessmentService;
        this.recommendationService = recommendationService;
        this.cutoffService = cutoffService;
        this.registrationService = registrationService;
        this.assistantService = assistantService;
        this.courseRepository = courseRepository;
        this.collegeRepository = collegeRepository;
    }

    @GetMapping("/me")
    public ResponseEntity<ApiResponse<Map<String, Object>>> me(Authentication auth) {
        StudentProfile profile = studentService.getProfileByEmail(auth.getName());
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "email", auth.getName(),
                "fullName", profile.getUser().getFullName(),
                "role", profile.getUser().getRole().name(),
                "completionPercentage", profile.calculateCompletionPercentage()
        ), "Authenticated profile"));
    }

    @GetMapping("/students/me")
    public ResponseEntity<ApiResponse<StudentProfileDto>> getMyProfile(Authentication auth) {
        StudentProfile p = studentService.getProfileByEmail(auth.getName());
        StudentProfileDto dto = new StudentProfileDto();
        dto.setPhone(p.getPhone());
        dto.setDateOfBirth(p.getDateOfBirth());
        dto.setCity(p.getCity());
        dto.setState(p.getState());
        dto.setCategoryQuota(p.getCategoryQuota());
        dto.setPreferredAdmissionRoute(p.getPreferredAdmissionRoute());
        dto.setPreferredLocations(p.getPreferredLocations());
        dto.setCareerInterests(p.getCareerInterests());
        dto.setAiConsentAccepted(p.getUser().isAiConsentAccepted());
        return ResponseEntity.ok(ApiResponse.ok(dto, "Student profile"));
    }

    @PutMapping("/students/me")
    public ResponseEntity<ApiResponse<String>> updateMyProfile(Authentication auth,
                                                               @Valid @RequestBody StudentProfileDto dto) {
        studentService.updateProfile(auth.getName(), dto);
        return ResponseEntity.ok(ApiResponse.ok("UPDATED", "Profile updated"));
    }

    @PostMapping("/academic-records")
    public ResponseEntity<ApiResponse<UUID>> addAcademicRecord(Authentication auth,
                                                               @Valid @RequestBody AcademicRecordRequest request) {
        AcademicRecord saved = studentService.addAcademicRecord(auth.getName(), request);
        return ResponseEntity.ok(ApiResponse.ok(saved.getId(), "Academic record saved"));
    }

    @PostMapping("/documents/upload-session")
    public ResponseEntity<ApiResponse<Map<String, Object>>> uploadDocument(
            Authentication auth,
            @RequestParam("documentType") DocumentType documentType,
            @RequestParam("file") MultipartFile file) {
        StudentDocument doc = documentService.uploadDocument(auth.getName(), documentType, file);
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "id", doc.getId(),
                "filename", doc.getOriginalFilename(),
                "status", doc.getVerificationStatus()
        ), "Document uploaded privately"));
    }

    @GetMapping("/documents/{id}")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getDocumentMetadata(Authentication auth, @PathVariable UUID id) {
        StudentDocument doc = documentService.getAuthorizedDocument(auth.getName(), id);
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "id", doc.getId(),
                "documentType", doc.getDocumentType(),
                "filename", doc.getOriginalFilename(),
                "verificationStatus", doc.getVerificationStatus(),
                "uploadedAt", doc.getUploadedAt()
        ), "Document metadata"));
    }

    @DeleteMapping("/documents/{id}")
    public ResponseEntity<ApiResponse<String>> deleteDocument(Authentication auth, @PathVariable UUID id) {
        documentService.deleteAuthorizedDocument(auth.getName(), id);
        return ResponseEntity.ok(ApiResponse.ok("DELETED", "Document deleted"));
    }

    @GetMapping("/assessments")
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> listAssessments() {
        var list = assessmentService.listActiveAssessments().stream()
                .map(a -> Map.<String, Object>of(
                        "id", a.getId(),
                        "title", a.getTitle(),
                        "version", a.getVersion(),
                        "durationMinutes", a.getDurationMinutes(),
                        "questionCount", a.getQuestions().size()
                )).toList();
        return ResponseEntity.ok(ApiResponse.ok(list, "Active assessments"));
    }

    @PostMapping("/assessments/{id}/attempts")
    public ResponseEntity<ApiResponse<UUID>> startAttempt(
            Authentication auth,
            @PathVariable UUID id,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey) {
        AssessmentAttempt attempt = assessmentService.startAttempt(auth.getName(), id, idempotencyKey);
        return ResponseEntity.ok(ApiResponse.ok(attempt.getId(), "Attempt started"));
    }

    @PostMapping("/attempts/{id}/submit")
    public ResponseEntity<ApiResponse<Map<String, Object>>> submitAttempt(
            Authentication auth,
            @PathVariable UUID id,
            @RequestBody Map<UUID, String> answers) {
        AssessmentResult result = assessmentService.submitAnswersAndScore(auth.getName(), id, answers);
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "resultId", result.getId(),
                "totalScore", result.getTotalScore(),
                "maxScore", result.getMaxScore(),
                "percentage", result.getPercentage(),
                "strengths", result.getStrengthsSummary()
        ), "Assessment scored"));
    }

    @GetMapping("/assessment-results/{id}")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getResult(Authentication auth, @PathVariable UUID id) {
        AssessmentResult r = assessmentService.getResultById(auth.getName(), id);
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "id", r.getId(),
                "totalScore", r.getTotalScore(),
                "maxScore", r.getMaxScore(),
                "percentage", r.getPercentage(),
                "domainScoresJson", r.getDomainScoresJson(),
                "strengths", r.getStrengthsSummary(),
                "improvements", r.getImprovementAreas()
        ), "Assessment result"));
    }

    @PostMapping("/recommendations/generate")
    public ResponseEntity<ApiResponse<UUID>> generateRecommendations(Authentication auth) {
        Recommendation rec = recommendationService.generateForStudent(auth.getName());
        return ResponseEntity.ok(ApiResponse.ok(rec.getId(), "Recommendations generated"));
    }

    @GetMapping("/recommendations/latest")
    public ResponseEntity<ApiResponse<Object>> latestRecommendations(Authentication auth) {
        Recommendation rec = recommendationService.getLatestRecommendation(auth.getName());
        if (rec == null) {
            return ResponseEntity.ok(ApiResponse.ok(List.of(), "No recommendations generated yet"));
        }
        var items = rec.getItems().stream().map(i -> Map.<String, Object>of(
                "course", i.getCourse().getName(),
                "college", i.getCourse().getCollege().getName(),
                "eligibility", i.getEligibilityStatus().getLabel(),
                "strengthAlignment", i.getStrengthAlignment().getLabel(),
                "suitabilityScore", i.getSuitabilityScore(),
                "cutoffComparison", i.getCutoffComparison().getLabel(),
                "explanation", i.getExplanation()
        )).toList();
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "rulesetVersion", rec.getRulesetVersion(),
                "cutoffDatasetVersion", rec.getCutoffDatasetVersion(),
                "items", items
        ), "Latest recommendations"));
    }

    @GetMapping("/courses")
    public ResponseEntity<ApiResponse<List<Map<String, Object>>>> searchCourses(@RequestParam(required = false) String domain) {
        List<Course> courses = (domain != null && !domain.isBlank())
                ? courseRepository.findByDomainCodeIgnoreCase(domain)
                : courseRepository.findAll();
        var list = courses.stream().map(c -> Map.<String, Object>of(
                "id", c.getId(),
                "code", c.getCode(),
                "name", c.getName(),
                "college", c.getCollege().getName(),
                "domain", c.getDomain().getName(),
                "admissionRoute", c.getAdmissionRoute(),
                "lastVerifiedAt", c.getLastVerifiedAt()
        )).toList();
        return ResponseEntity.ok(ApiResponse.ok(list, "Courses"));
    }

    @GetMapping("/colleges")
    public ResponseEntity<ApiResponse<List<College>>> searchColleges() {
        return ResponseEntity.ok(ApiResponse.ok(collegeRepository.findAll(), "Colleges"));
    }

    @GetMapping("/cutoffs/compare")
    public ResponseEntity<ApiResponse<List<CutoffComparisonView>>> compareCutoffs(Authentication auth) {
        return ResponseEntity.ok(ApiResponse.ok(cutoffService.compareForStudent(auth.getName()), "Historical cutoff comparison"));
    }

    @PostMapping("/shortlists")
    public ResponseEntity<ApiResponse<String>> addShortlist(Authentication auth, @RequestParam UUID courseId) {
        registrationService.addToShortlist(auth.getName(), courseId, "");
        return ResponseEntity.ok(ApiResponse.ok("ADDED", "Added to shortlist"));
    }

    @PostMapping("/registrations")
    public ResponseEntity<ApiResponse<UUID>> startRegistration(Authentication auth, @RequestParam UUID courseId) {
        RegistrationApplication app = registrationService.startRegistration(auth.getName(), courseId);
        return ResponseEntity.ok(ApiResponse.ok(app.getId(), "Registration workflow started"));
    }

    @GetMapping("/registrations/{id}")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getRegistration(Authentication auth, @PathVariable UUID id) {
        RegistrationApplication app = registrationService.getAuthorizedApplication(auth.getName(), id);
        return ResponseEntity.ok(ApiResponse.ok(Map.of(
                "id", app.getId(),
                "course", app.getCourse().getName(),
                "college", app.getCourse().getCollege().getName(),
                "status", app.getStatus(),
                "completionPercentage", app.getCompletionPercentage(),
                "officialPortalUrl", app.getOfficialPortalUrl()
        ), "Registration status"));
    }

    @PostMapping("/registrations/{id}/tasks/{taskId}/complete")
    public ResponseEntity<ApiResponse<String>> completeTask(Authentication auth, @PathVariable UUID id, @PathVariable UUID taskId) {
        registrationService.completeTask(auth.getName(), id, taskId);
        return ResponseEntity.ok(ApiResponse.ok("COMPLETED", "Task marked complete"));
    }

    @PostMapping("/assistant/message")
    public ResponseEntity<ApiResponse<AssistantResponse>> askAssistant(Authentication auth,
                                                                       @Valid @RequestBody AssistantRequest request) {
        return ResponseEntity.ok(ApiResponse.ok(
                assistantService.askAssistant(auth.getName(), request.question()),
                "Assistant response"
        ));
    }

    @GetMapping("/admin/cutoffs/template")
    @PreAuthorize("hasRole('ADMIN')")
    public ResponseEntity<String> downloadCutoffTemplate() {
        return ResponseEntity.ok(cutoffService.csvTemplate());
    }
}
