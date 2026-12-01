package com.lira.service;

import com.lira.audit.AuditService;
import com.lira.dto.RegisterRequest;
import com.lira.entity.Shortlist;
import com.lira.entity.Student;
import com.lira.entity.StudentProfile;
import com.lira.entity.User;
import com.lira.exception.InvalidAcademicRecordException;
import com.lira.repository.ShortlistRepository;
import com.lira.repository.StudentProfileRepository;
import com.lira.repository.UserRepository;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    private final UserRepository userRepository;
    private final StudentProfileRepository studentProfileRepository;
    private final ShortlistRepository shortlistRepository;
    private final PasswordEncoder passwordEncoder;
    private final AuditService auditService;

    public AuthService(UserRepository userRepository,
                       StudentProfileRepository studentProfileRepository,
                       ShortlistRepository shortlistRepository,
                       PasswordEncoder passwordEncoder,
                       AuditService auditService) {
        this.userRepository = userRepository;
        this.studentProfileRepository = studentProfileRepository;
        this.shortlistRepository = shortlistRepository;
        this.passwordEncoder = passwordEncoder;
        this.auditService = auditService;
    }

    @Transactional
    public StudentProfile registerStudent(RegisterRequest request) {
        String normalizedEmail = request.getEmail().trim().toLowerCase();
        if (userRepository.existsByEmailIgnoreCase(normalizedEmail)) {
            throw new InvalidAcademicRecordException("An account with this email already exists.");
        }

        Student student = new Student(
                normalizedEmail,
                passwordEncoder.encode(request.getPassword()),
                request.getFullName().trim()
        );
        student.setConsentAccepted(request.isConsentAccepted());
        student.setAiConsentAccepted(request.isAiConsentAccepted());
        User savedUser = userRepository.save(student);

        StudentProfile profile = new StudentProfile(savedUser);
        profile.setPrivacyNoticeVersion("v2.0-2026");
        StudentProfile savedProfile = studentProfileRepository.save(profile);

        shortlistRepository.save(new Shortlist(savedProfile));
        auditService.record(normalizedEmail, "STUDENT", "REGISTER_ACCOUNT",
                "User", savedUser.getId().toString(), "Student registered with privacy consent.");
        return savedProfile;
    }
}
