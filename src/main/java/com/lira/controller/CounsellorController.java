package com.lira.controller;

import com.lira.entity.RegistrationApplication;
import com.lira.exception.RegistrationStateException;
import com.lira.repository.RegistrationApplicationRepository;
import com.lira.repository.StudentProfileRepository;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;

import java.util.UUID;

@Controller
@RequestMapping("/counsellor")
@PreAuthorize("hasAnyRole('COUNSELLOR', 'ADMIN')")
public class CounsellorController {

    private final StudentProfileRepository studentProfileRepository;
    private final RegistrationApplicationRepository applicationRepository;

    public CounsellorController(StudentProfileRepository studentProfileRepository,
                                RegistrationApplicationRepository applicationRepository) {
        this.studentProfileRepository = studentProfileRepository;
        this.applicationRepository = applicationRepository;
    }

    @GetMapping("/dashboard")
    public String dashboard(Model model) {
        model.addAttribute("students", studentProfileRepository.findAll());
        model.addAttribute("applications", applicationRepository.findAll());
        return "counsellor/dashboard";
    }

    @PostMapping("/applications/{id}/notes")
    public String addNote(@PathVariable UUID id,
                          @RequestParam String note,
                          RedirectAttributes redirectAttributes) {
        RegistrationApplication app = applicationRepository.findById(id)
                .orElseThrow(() -> new RegistrationStateException("Application not found."));
        app.setCounsellorNotes(note);
        applicationRepository.save(app);
        redirectAttributes.addFlashAttribute("successMessage", "Counselling note saved.");
        return "redirect:/counsellor/dashboard";
    }
}
