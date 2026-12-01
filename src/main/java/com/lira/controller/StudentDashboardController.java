package com.lira.controller;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.lira.dto.*;
import com.lira.entity.*;
import com.lira.enums.DocumentType;
import com.lira.enums.InstitutionType;
import com.lira.repository.CollegeRepository;
import com.lira.repository.CourseRepository;
import com.lira.repository.DomainRepository;
import com.lira.service.StudentService;
import com.lira.service.ai.AssistantService;
import com.lira.service.assessment.AssessmentService;
import com.lira.service.cutoff.CutoffService;
import com.lira.service.document.DocumentService;
import com.lira.service.recommendation.RecommendationService;
import com.lira.service.registration.RegistrationService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import org.springframework.core.io.InputStreamResource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.validation.BindingResult;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

import java.util.*;

@Controller
@RequestMapping("/student")
@PreAuthorize("hasRole('STUDENT')")
public class StudentDashboardController {

    private final StudentService studentService;
    private final DocumentService documentService;
    private final AssessmentService assessmentService;
    private final RecommendationService recommendationService;
    private final CutoffService cutoffService;
    private final RegistrationService registrationService;
    private final AssistantService assistantService;
    private final CourseRepository courseRepository;
    private final CollegeRepository collegeRepository;
    private final DomainRepository domainRepository;
    private final ObjectMapper objectMapper;

    public StudentDashboardController(StudentService studentService,
                                      DocumentService documentService,
                                      AssessmentService assessmentService,
                                      RecommendationService recommendationService,
                                      CutoffService cutoffService,
                                      RegistrationService registrationService,
                                      AssistantService assistantService,
                                      CourseRepository courseRepository,
                                      CollegeRepository collegeRepository,
                                      DomainRepository domainRepository,
                                      ObjectMapper objectMapper) {
        this.studentService = studentService;
        this.documentService = documentService;
        this.assessmentService = assessmentService;
        this.recommendationService = recommendationService;
        this.cutoffService = cutoffService;
        this.registrationService = registrationService;
        this.assistantService = assistantService;
        this.courseRepository = courseRepository;
        this.collegeRepository = collegeRepository;
        this.domainRepository = domainRepository;
        this.objectMapper = objectMapper;
    }

    @GetMapping("/dashboard")
    public String dashboard(Authentication auth, Model model) {
        StudentProfile profile = studentService.getProfileByEmail(auth.getName());
        List<StudentDocument> docs = documentService.listMyDocuments(auth.getName());
        AssessmentResult latestResult = assessmentService.getLatestResult(auth.getName());
        Recommendation latestRec = recommendationService.getLatestRecommendation(auth.getName());
        Shortlist shortlist = registrationService.getOrCreateShortlist(auth.getName());
        List<RegistrationApplication> apps = registrationService.listMyApplications(auth.getName());

        model.addAttribute("activeNav", "dashboard");
        model.addAttribute("profile", profile);
        model.addAttribute("completionPct", profile.calculateCompletionPercentage());
        model.addAttribute("documentCount", docs.size());
        model.addAttribute("latestResult", latestResult);
        model.addAttribute("latestRec", latestRec);
        model.addAttribute("shortlistCount", shortlist.getItems().size());
        model.addAttribute("applications", apps);
        return "student/dashboard";
    }

    @GetMapping("/profile")
    public String profileForm(Authentication auth, Model model) {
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

        model.addAttribute("activeNav", "profile");
        model.addAttribute("profile", p);
        model.addAttribute("profileDto", dto);
        return "student/profile";
    }

    @PostMapping("/profile")
    public String updateProfile(Authentication auth,
                                @Valid @ModelAttribute("profileDto") StudentProfileDto dto,
                                BindingResult bindingResult,
                                RedirectAttributes redirectAttributes,
                                Model model) {
        if (bindingResult.hasErrors()) {
            model.addAttribute("activeNav", "profile");
            model.addAttribute("profile", studentService.getProfileByEmail(auth.getName()));
            return "student/profile";
        }
        studentService.updateProfile(auth.getName(), dto);
        redirectAttributes.addFlashAttribute("successMessage", "Profile updated successfully.");
        return "redirect:/student/profile";
    }

    @GetMapping("/academics")
    public String academics(Authentication auth, Model model) {
        StudentProfile profile = studentService.getProfileByEmail(auth.getName());
        AcademicRecordRequest req = new AcademicRecordRequest();
        req.setSubjectMarks(List.of(
                new SubjectMarkDto("Mathematics", null, 100),
                new SubjectMarkDto("Physics", null, 100),
                new SubjectMarkDto("Chemistry", null, 100),
                new SubjectMarkDto("Computer Science", null, 100)
        ));
        model.addAttribute("activeNav", "academics");
        model.addAttribute("records", studentService.getAcademicRecords(profile));
        model.addAttribute("academicRequest", req);
        return "student/academics";
    }

    @PostMapping("/academics")
    public String addAcademicRecord(Authentication auth,
                                    @Valid @ModelAttribute("academicRequest") AcademicRecordRequest req,
                                    BindingResult bindingResult,
                                    RedirectAttributes redirectAttributes,
                                    Model model) {
        if (bindingResult.hasErrors()) {
            StudentProfile profile = studentService.getProfileByEmail(auth.getName());
            model.addAttribute("activeNav", "academics");
            model.addAttribute("records", studentService.getAcademicRecords(profile));
            return "student/academics";
        }
        try {
            studentService.addAcademicRecord(auth.getName(), req);
            redirectAttributes.addFlashAttribute("successMessage", "Academic record saved and confirmed.");
        } catch (Exception e) {
            redirectAttributes.addFlashAttribute("errorMessage", e.getMessage());
        }
        return "redirect:/student/academics";
    }

    @GetMapping("/documents")
    public String documents(Authentication auth, Model model) {
        model.addAttribute("activeNav", "documents");
        model.addAttribute("documents", documentService.listMyDocuments(auth.getName()));
        model.addAttribute("documentTypes", DocumentType.values());
        return "student/documents";
    }

    @PostMapping("/documents/upload")
    public String uploadDocument(Authentication auth,
                                 @RequestParam("documentType") DocumentType documentType,
                                 @RequestParam("file") MultipartFile file,
                                 RedirectAttributes redirectAttributes) {
        try {
            documentService.uploadDocument(auth.getName(), documentType, file);
            redirectAttributes.addFlashAttribute("successMessage", "Document uploaded to private storage.");
        } catch (Exception e) {
            redirectAttributes.addFlashAttribute("errorMessage", e.getMessage());
        }
        return "redirect:/student/documents";
    }

    @GetMapping("/documents/{id}/download")
    public ResponseEntity<InputStreamResource> downloadDocument(Authentication auth, @PathVariable UUID id) {
        StudentDocument doc = documentService.getAuthorizedDocument(auth.getName(), id);
        var stream = documentService.openAuthorizedStream(auth.getName(), id);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"" + doc.getOriginalFilename() + "\"")
                .contentType(MediaType.parseMediaType(doc.getMimeType()))
                .body(new InputStreamResource(stream));
    }

    @PostMapping("/documents/{id}/delete")
    public String deleteDocument(Authentication auth, @PathVariable UUID id, RedirectAttributes redirectAttributes) {
        documentService.deleteAuthorizedDocument(auth.getName(), id);
        redirectAttributes.addFlashAttribute("successMessage", "Document deleted.");
        return "redirect:/student/documents";
    }

    @GetMapping("/assessment")
    public String assessmentList(Authentication auth, Model model) {
        model.addAttribute("activeNav", "assessment");
        model.addAttribute("assessments", assessmentService.listActiveAssessments());
        model.addAttribute("latestResult", assessmentService.getLatestResult(auth.getName()));
        return "student/assessment";
    }

    @PostMapping("/assessment/{id}/start")
    public String startAssessment(Authentication auth, @PathVariable UUID id, Model model) {
        AssessmentAttempt attempt = assessmentService.startAttempt(auth.getName(), id, UUID.randomUUID().toString());
        model.addAttribute("activeNav", "assessment");
        model.addAttribute("attempt", attempt);
        model.addAttribute("assessment", attempt.getAssessment());
        return "student/assessment-take";
    }

    @PostMapping("/assessment/attempts/{attemptId}/submit")
    public String submitAssessment(Authentication auth,
                                   @PathVariable UUID attemptId,
                                   HttpServletRequest request,
                                   RedirectAttributes redirectAttributes) {
        Map<UUID, String> answers = new HashMap<>();
        request.getParameterMap().forEach((key, values) -> {
            if (key.startsWith("q_") && values != null && values.length > 0 && !values[0].isBlank()) {
                answers.put(UUID.fromString(key.substring(2)), values[0]);
            }
        });
        AssessmentResult result = assessmentService.submitAnswersAndScore(auth.getName(), attemptId, answers);
        redirectAttributes.addFlashAttribute("successMessage",
                "Assessment submitted. Score: " + result.getTotalScore() + " / " + result.getMaxScore());
        return "redirect:/student/results";
    }

    @GetMapping("/results")
    public String results(Authentication auth, Model model) {
        AssessmentResult latest = assessmentService.getLatestResult(auth.getName());
        model.addAttribute("activeNav", "results");
        model.addAttribute("result", latest);
        model.addAttribute("domainScores", parseDomainScores(latest));
        return "student/results";
    }

    @GetMapping("/strengths")
    public String strengths(Authentication auth, Model model) {
        AssessmentResult latest = assessmentService.getLatestResult(auth.getName());
        model.addAttribute("activeNav", "strengths");
        model.addAttribute("result", latest);
        model.addAttribute("domainScores", parseDomainScores(latest));
        return "student/strengths";
    }

    @GetMapping("/recommendations")
    public String recommendations(Authentication auth, Model model) {
        model.addAttribute("activeNav", "recommendations");
        model.addAttribute("recommendation", recommendationService.getLatestRecommendation(auth.getName()));
        return "student/recommendations";
    }

    @PostMapping("/recommendations/generate")
    public String generateRecommendations(Authentication auth, RedirectAttributes redirectAttributes) {
        recommendationService.generateForStudent(auth.getName());
        redirectAttributes.addFlashAttribute("successMessage", "Recommendations updated using LiRa deterministic ruleset.");
        return "redirect:/student/recommendations";
    }

    @GetMapping("/cutoffs")
    public String cutoffs(Authentication auth, Model model) {
        model.addAttribute("activeNav", "cutoffs");
        model.addAttribute("comparisons", cutoffService.compareForStudent(auth.getName()));
        model.addAttribute("allCutoffs", cutoffService.listActiveCutoffs());
        return "student/cutoffs";
    }

    @GetMapping("/colleges")
    public String colleges(@RequestParam(required = false) String domain,
                           @RequestParam(required = false) InstitutionType type,
                           Model model) {
        List<Course> courses = courseRepository.findAll().stream()
                .filter(c -> domain == null || domain.isBlank() || c.getDomain().getCode().equalsIgnoreCase(domain))
                .filter(c -> type == null || c.getCollege().getInstitutionType() == type)
                .toList();

        model.addAttribute("activeNav", "colleges");
        model.addAttribute("courses", courses);
        model.addAttribute("domains", domainRepository.findByActiveTrueOrderByNameAsc());
        model.addAttribute("institutionTypes", InstitutionType.values());
        model.addAttribute("selectedDomain", domain);
        model.addAttribute("selectedType", type);
        return "student/colleges";
    }

    @GetMapping("/compare")
    public String compare(Authentication auth, Model model) {
        Shortlist shortlist = registrationService.getOrCreateShortlist(auth.getName());
        model.addAttribute("activeNav", "compare");
        model.addAttribute("shortlistItems", shortlist.getItems());
        return "student/compare";
    }

    @GetMapping("/shortlist")
    public String shortlist(Authentication auth, Model model) {
        model.addAttribute("activeNav", "shortlist");
        model.addAttribute("shortlist", registrationService.getOrCreateShortlist(auth.getName()));
        return "student/shortlist";
    }

    @PostMapping("/shortlist/add")
    public String addShortlist(Authentication auth,
                               @RequestParam UUID courseId,
                               @RequestParam(required = false) String notes,
                               RedirectAttributes redirectAttributes) {
        registrationService.addToShortlist(auth.getName(), courseId, notes);
        redirectAttributes.addFlashAttribute("successMessage", "Course added to your shortlist.");
        return "redirect:/student/shortlist";
    }

    @PostMapping("/shortlist/remove")
    public String removeShortlist(Authentication auth, @RequestParam UUID courseId, RedirectAttributes redirectAttributes) {
        registrationService.removeFromShortlist(auth.getName(), courseId);
        redirectAttributes.addFlashAttribute("successMessage", "Removed from shortlist.");
        return "redirect:/student/shortlist";
    }

    @GetMapping("/registrations")
    public String registrations(Authentication auth, Model model) {
        model.addAttribute("activeNav", "registrations");
        model.addAttribute("applications", registrationService.listMyApplications(auth.getName()));
        model.addAttribute("shortlist", registrationService.getOrCreateShortlist(auth.getName()));
        return "student/registrations";
    }

    @PostMapping("/registrations/start")
    public String startRegistration(Authentication auth, @RequestParam UUID courseId, RedirectAttributes redirectAttributes) {
        registrationService.startRegistration(auth.getName(), courseId);
        redirectAttributes.addFlashAttribute("successMessage", "Guided registration checklist started.");
        return "redirect:/student/registrations";
    }

    @PostMapping("/registrations/{appId}/tasks/{taskId}/complete")
    public String completeTask(Authentication auth, @PathVariable UUID appId, @PathVariable UUID taskId,
                               RedirectAttributes redirectAttributes) {
        registrationService.completeTask(auth.getName(), appId, taskId);
        redirectAttributes.addFlashAttribute("successMessage", "Checklist task marked completed.");
        return "redirect:/student/registrations";
    }

    @PostMapping("/registrations/{appId}/confirm")
    public String confirmSubmission(Authentication auth,
                                    @PathVariable UUID appId,
                                    @RequestParam(defaultValue = "false") boolean explicitConfirmation,
                                    RedirectAttributes redirectAttributes) {
        try {
            registrationService.confirmSubmission(auth.getName(), appId, explicitConfirmation);
            redirectAttributes.addFlashAttribute("successMessage", "Registration submission confirmed.");
        } catch (Exception e) {
            redirectAttributes.addFlashAttribute("errorMessage", e.getMessage());
        }
        return "redirect:/student/registrations";
    }

    @GetMapping("/assistant")
    public String assistant(Authentication auth, Model model) {
        model.addAttribute("activeNav", "assistant");
        model.addAttribute("conversation", assistantService.getLatestConversation(auth.getName()));
        model.addAttribute("profile", studentService.getProfileByEmail(auth.getName()));
        return "student/assistant";
    }

    @PostMapping("/assistant/ask")
    public String askAssistant(Authentication auth,
                               @RequestParam String question,
                               RedirectAttributes redirectAttributes) {
        AssistantResponse resp = assistantService.askAssistant(auth.getName(), question);
        if (resp.fallbackUsed()) {
            redirectAttributes.addFlashAttribute("infoMessage", "Displayed deterministic LiRa summary (live Gemini unavailable or consent off).");
        }
        return "redirect:/student/assistant";
    }

    @GetMapping("/settings")
    public String settings(Authentication auth, Model model) {
        model.addAttribute("activeNav", "settings");
        model.addAttribute("profile", studentService.getProfileByEmail(auth.getName()));
        return "student/settings";
    }

    private Map<String, Double> parseDomainScores(AssessmentResult result) {
        if (result == null || result.getDomainScoresJson() == null) return Map.of();
        try {
            return objectMapper.readValue(result.getDomainScoresJson(), new TypeReference<>() {});
        } catch (Exception e) {
            return Map.of();
        }
    }
}
