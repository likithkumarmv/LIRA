package com.lira.controller;

import com.lira.audit.AuditService;
import com.lira.dto.CutoffImportReport;
import com.lira.entity.College;
import com.lira.entity.Course;
import com.lira.entity.Domain;
import com.lira.enums.InstitutionType;
import com.lira.repository.*;
import com.lira.service.cutoff.CutoffService;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

import java.time.LocalDate;
import java.util.UUID;

@Controller
@RequestMapping("/admin")
@PreAuthorize("hasRole('ADMIN')")
public class AdminController {

    private final StudentProfileRepository studentProfileRepository;
    private final CollegeRepository collegeRepository;
    private final CourseRepository courseRepository;
    private final DomainRepository domainRepository;
    private final AssessmentRepository assessmentRepository;
    private final CutoffDatasetRepository cutoffDatasetRepository;
    private final CutoffRecordRepository cutoffRecordRepository;
    private final RegistrationApplicationRepository registrationApplicationRepository;
    private final CutoffService cutoffService;
    private final AuditService auditService;

    public AdminController(StudentProfileRepository studentProfileRepository,
                           CollegeRepository collegeRepository,
                           CourseRepository courseRepository,
                           DomainRepository domainRepository,
                           AssessmentRepository assessmentRepository,
                           CutoffDatasetRepository cutoffDatasetRepository,
                           CutoffRecordRepository cutoffRecordRepository,
                           RegistrationApplicationRepository registrationApplicationRepository,
                           CutoffService cutoffService,
                           AuditService auditService) {
        this.studentProfileRepository = studentProfileRepository;
        this.collegeRepository = collegeRepository;
        this.courseRepository = courseRepository;
        this.domainRepository = domainRepository;
        this.assessmentRepository = assessmentRepository;
        this.cutoffDatasetRepository = cutoffDatasetRepository;
        this.cutoffRecordRepository = cutoffRecordRepository;
        this.registrationApplicationRepository = registrationApplicationRepository;
        this.cutoffService = cutoffService;
        this.auditService = auditService;
    }

    @GetMapping("/overview")
    public String overview(Model model) {
        model.addAttribute("activeNav", "overview");
        model.addAttribute("studentCount", studentProfileRepository.count());
        model.addAttribute("collegeCount", collegeRepository.count());
        model.addAttribute("courseCount", courseRepository.count());
        model.addAttribute("cutoffCount", cutoffRecordRepository.count());
        model.addAttribute("registrationCount", registrationApplicationRepository.count());
        model.addAttribute("recentEvents", auditService.recentEvents());
        return "admin/overview";
    }

    @GetMapping("/students")
    public String students(Model model) {
        model.addAttribute("activeNav", "students");
        model.addAttribute("students", studentProfileRepository.findAll());
        return "admin/students";
    }

    @GetMapping("/colleges")
    public String colleges(Model model) {
        model.addAttribute("activeNav", "colleges");
        model.addAttribute("colleges", collegeRepository.findAll());
        model.addAttribute("institutionTypes", InstitutionType.values());
        return "admin/colleges";
    }

    @PostMapping("/colleges")
    public String addCollege(Authentication auth,
                             @RequestParam String code,
                             @RequestParam String name,
                             @RequestParam String city,
                             @RequestParam String state,
                             @RequestParam InstitutionType institutionType,
                             @RequestParam String admissionAuthority,
                             @RequestParam String officialWebsite,
                             RedirectAttributes redirectAttributes) {
        College saved = collegeRepository.save(new College(
                code.trim().toUpperCase(), name.trim(), "", city.trim(), state.trim(),
                institutionType, admissionAuthority.trim(), officialWebsite.trim(),
                "Admin Verified", LocalDate.now()
        ));
        auditService.record(auth.getName(), "ADMIN", "ADD_COLLEGE", "College", saved.getId().toString(), name);
        redirectAttributes.addFlashAttribute("successMessage", "College added.");
        return "redirect:/admin/colleges";
    }

    @GetMapping("/courses")
    public String courses(Model model) {
        model.addAttribute("activeNav", "courses");
        model.addAttribute("courses", courseRepository.findAll());
        model.addAttribute("colleges", collegeRepository.findAll());
        model.addAttribute("domains", domainRepository.findAll());
        return "admin/courses";
    }

    @PostMapping("/courses")
    public String addCourse(Authentication auth,
                            @RequestParam UUID collegeId,
                            @RequestParam UUID domainId,
                            @RequestParam String code,
                            @RequestParam String name,
                            @RequestParam String degreeLevel,
                            @RequestParam String admissionRoute,
                            @RequestParam(required = false) Double minPercentage,
                            @RequestParam(required = false) String requiredSubjects,
                            RedirectAttributes redirectAttributes) {
        College college = collegeRepository.findById(collegeId).orElseThrow();
        Domain domain = domainRepository.findById(domainId).orElseThrow();
        Course saved = courseRepository.save(new Course(
                college, domain, code.trim().toUpperCase(), name.trim(), degreeLevel,
                admissionRoute, minPercentage, requiredSubjects, null, false,
                college.getOfficialWebsite(), LocalDate.now()
        ));
        auditService.record(auth.getName(), "ADMIN", "ADD_COURSE", "Course", saved.getId().toString(), name);
        redirectAttributes.addFlashAttribute("successMessage", "Course added.");
        return "redirect:/admin/courses";
    }

    @GetMapping("/domains")
    public String domains(Model model) {
        model.addAttribute("activeNav", "domains");
        model.addAttribute("domains", domainRepository.findAll());
        return "admin/domains";
    }

    @PostMapping("/domains")
    public String addDomain(Authentication auth,
                            @RequestParam String code,
                            @RequestParam String name,
                            @RequestParam String description,
                            @RequestParam String keySubjects,
                            RedirectAttributes redirectAttributes) {
        Domain saved = domainRepository.save(new Domain(code.trim().toUpperCase(), name.trim(), description, keySubjects));
        auditService.record(auth.getName(), "ADMIN", "ADD_DOMAIN", "Domain", saved.getId().toString(), name);
        redirectAttributes.addFlashAttribute("successMessage", "Domain added.");
        return "redirect:/admin/domains";
    }

    @GetMapping("/assessments")
    public String assessments(Model model) {
        model.addAttribute("activeNav", "assessments");
        model.addAttribute("assessments", assessmentRepository.findAll());
        return "admin/assessments";
    }

    @GetMapping("/cutoffs")
    public String cutoffs(Model model) {
        model.addAttribute("activeNav", "cutoffs");
        model.addAttribute("datasets", cutoffDatasetRepository.findAll());
        model.addAttribute("records", cutoffRecordRepository.findByDatasetActiveTrueOrderByCutoffYearDesc());
        return "admin/cutoffs";
    }

    @PostMapping("/cutoffs/import")
    public String importCutoffs(Authentication auth,
                                @RequestParam String versionLabel,
                                @RequestParam String admissionAuthority,
                                @RequestParam int academicYear,
                                @RequestParam String sourceName,
                                @RequestParam("file") MultipartFile file,
                                RedirectAttributes redirectAttributes) {
        try {
            CutoffImportReport report = cutoffService.importCsv(
                    auth.getName(), versionLabel, admissionAuthority, academicYear, sourceName, file.getInputStream());
            redirectAttributes.addFlashAttribute("importReport", report);
            redirectAttributes.addFlashAttribute("successMessage",
                    "Imported " + report.importedRows() + " of " + report.totalRows() + " rows.");
        } catch (Exception e) {
            redirectAttributes.addFlashAttribute("errorMessage", e.getMessage());
        }
        return "redirect:/admin/cutoffs";
    }

    @GetMapping("/cutoffs/template")
    public ResponseEntity<String> downloadTemplate() {
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"lira-cutoff-template.csv\"")
                .contentType(MediaType.parseMediaType("text/csv"))
                .body(cutoffService.csvTemplate());
    }

    @GetMapping("/registrations")
    public String registrations(Model model) {
        model.addAttribute("activeNav", "registrations");
        model.addAttribute("applications", registrationApplicationRepository.findAll());
        return "admin/registrations";
    }

    @GetMapping("/audit")
    public String audit(Model model) {
        model.addAttribute("activeNav", "audit");
        model.addAttribute("events", auditService.recentEvents());
        return "admin/audit";
    }

    @GetMapping("/settings")
    public String settings(Model model) {
        model.addAttribute("activeNav", "settings");
        return "admin/settings";
    }
}
