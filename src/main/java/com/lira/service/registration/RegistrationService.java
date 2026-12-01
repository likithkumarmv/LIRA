package com.lira.service.registration;

import com.lira.audit.AuditService;
import com.lira.entity.*;
import com.lira.enums.RegistrationStatus;
import com.lira.exception.RegistrationStateException;
import com.lira.repository.CourseRepository;
import com.lira.repository.RegistrationApplicationRepository;
import com.lira.repository.ShortlistRepository;
import com.lira.service.StudentService;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

@Service
public class RegistrationService {

    private final RegistrationApplicationRepository applicationRepository;
    private final ShortlistRepository shortlistRepository;
    private final CourseRepository courseRepository;
    private final StudentService studentService;
    private final AuditService auditService;

    public RegistrationService(RegistrationApplicationRepository applicationRepository,
                               ShortlistRepository shortlistRepository,
                               CourseRepository courseRepository,
                               StudentService studentService,
                               AuditService auditService) {
        this.applicationRepository = applicationRepository;
        this.shortlistRepository = shortlistRepository;
        this.courseRepository = courseRepository;
        this.studentService = studentService;
        this.auditService = auditService;
    }

    @Transactional
    public Shortlist getOrCreateShortlist(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        return shortlistRepository.findByStudentId(student.getId())
                .orElseGet(() -> shortlistRepository.save(new Shortlist(student)));
    }

    @Transactional
    public void addToShortlist(String email, UUID courseId, String notes) {
        Shortlist shortlist = getOrCreateShortlist(email);
        Course course = courseRepository.findById(courseId)
                .orElseThrow(() -> new RegistrationStateException("Course not found."));
        shortlist.addItem(course, notes);
        shortlistRepository.save(shortlist);
    }

    @Transactional
    public void removeFromShortlist(String email, UUID courseId) {
        Shortlist shortlist = getOrCreateShortlist(email);
        shortlist.removeItemByCourseId(courseId);
        shortlistRepository.save(shortlist);
    }

    @Transactional(readOnly = true)
    public List<RegistrationApplication> listMyApplications(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        return applicationRepository.findByStudentIdOrderByUpdatedAtDesc(student.getId());
    }

    @Transactional
    public RegistrationApplication startRegistration(String email, UUID courseId) {
        StudentProfile student = studentService.getProfileByEmail(email);
        Course course = courseRepository.findById(courseId)
                .orElseThrow(() -> new RegistrationStateException("Selected course not found."));

        String portalUrl = course.getOfficialCourseUrl() != null && !course.getOfficialCourseUrl().isBlank()
                ? course.getOfficialCourseUrl()
                : course.getCollege().getOfficialWebsite();

        RegistrationApplication app = new RegistrationApplication(student, course, portalUrl);
        app.setStatus(RegistrationStatus.DETAILS_PENDING);
        app.addTask(new RegistrationTask("Confirm personal & category details",
                "Verify name, date of birth, and category/quota match official ID.", true, LocalDate.now().plusDays(14)));
        app.addTask(new RegistrationTask("Upload qualifying marks card",
                "Upload PDF/PNG marks card and confirm subject-wise marks.", true, LocalDate.now().plusDays(14)));
        app.addTask(new RegistrationTask("Upload identity & eligibility proof",
                "Upload valid government ID and category certificate if applicable.", true, LocalDate.now().plusDays(21)));
        app.addTask(new RegistrationTask("Review official portal instructions",
                "Open the official admission portal link and verify counselling dates.", true, LocalDate.now().plusDays(25)));

        RegistrationApplication saved = applicationRepository.save(app);
        auditService.record(email, "STUDENT", "START_REGISTRATION", "RegistrationApplication",
                saved.getId().toString(), course.getCollege().getName() + " - " + course.getName());
        return saved;
    }

    @Transactional(readOnly = true)
    public RegistrationApplication getAuthorizedApplication(String email, UUID applicationId) {
        StudentProfile student = studentService.getProfileByEmail(email);
        return applicationRepository.findByIdAndStudentId(applicationId, student.getId())
                .orElseThrow(() -> new RegistrationStateException("Registration application not found or unauthorized."));
    }

    @Transactional
    public RegistrationApplication completeTask(String email, UUID applicationId, UUID taskId) {
        RegistrationApplication app = getAuthorizedApplication(email, applicationId);
        RegistrationTask task = app.getTasks().stream()
                .filter(t -> t.getId().equals(taskId))
                .findFirst()
                .orElseThrow(() -> new RegistrationStateException("Checklist task not found."));
        task.markCompleted();

        boolean allRequiredDone = app.getTasks().stream()
                .filter(RegistrationTask::isRequired)
                .allMatch(RegistrationTask::isCompleted);
        if (allRequiredDone && app.getStatus() != RegistrationStatus.SUBMITTED) {
            app.setStatus(RegistrationStatus.READY_FOR_REVIEW);
        }
        return applicationRepository.save(app);
    }

    @Transactional
    public RegistrationApplication confirmSubmission(String email, UUID applicationId, boolean explicitConfirmation) {
        if (!explicitConfirmation) {
            throw new RegistrationStateException("Explicit student confirmation is required before marking submission.");
        }
        RegistrationApplication app = getAuthorizedApplication(email, applicationId);
        boolean allRequiredDone = app.getTasks().stream()
                .filter(RegistrationTask::isRequired)
                .allMatch(RegistrationTask::isCompleted);
        if (!allRequiredDone) {
            throw new RegistrationStateException("All required checklist tasks must be completed before submission confirmation.");
        }
        app.setStudentConfirmedSubmission(true);
        app.setStatus(RegistrationStatus.SUBMITTED);
        RegistrationApplication saved = applicationRepository.save(app);
        auditService.record(email, "STUDENT", "CONFIRM_REGISTRATION_SUBMISSION", "RegistrationApplication",
                saved.getId().toString(), "Student confirmed external portal handoff/submission.");
        return saved;
    }
}
