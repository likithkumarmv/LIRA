package com.lira.service;

import com.lira.audit.AuditService;
import com.lira.dto.AcademicRecordRequest;
import com.lira.dto.StudentProfileDto;
import com.lira.dto.SubjectMarkDto;
import com.lira.entity.AcademicRecord;
import com.lira.entity.StudentProfile;
import com.lira.entity.SubjectMark;
import com.lira.enums.GradingScale;
import com.lira.exception.InvalidAcademicRecordException;
import com.lira.exception.StudentNotFoundException;
import com.lira.repository.AcademicRecordRepository;
import com.lira.repository.StudentProfileRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class StudentService {

    private final StudentProfileRepository profileRepository;
    private final AcademicRecordRepository academicRecordRepository;
    private final AuditService auditService;

    public StudentService(StudentProfileRepository profileRepository,
                          AcademicRecordRepository academicRecordRepository,
                          AuditService auditService) {
        this.profileRepository = profileRepository;
        this.academicRecordRepository = academicRecordRepository;
        this.auditService = auditService;
    }

    @Transactional(readOnly = true)
    public StudentProfile getProfileByEmail(String email) {
        return profileRepository.findByUserEmailIgnoreCase(email)
                .orElseThrow(() -> new StudentNotFoundException("Student profile not found for " + email));
    }

    @Transactional
    public StudentProfile updateProfile(String email, StudentProfileDto dto) {
        StudentProfile profile = getProfileByEmail(email);
        profile.setPhone(dto.getPhone());
        profile.setDateOfBirth(dto.getDateOfBirth());
        profile.setCity(dto.getCity());
        profile.setState(dto.getState());
        profile.setCategoryQuota(dto.getCategoryQuota() != null ? dto.getCategoryQuota().toUpperCase() : "GENERAL");
        profile.setPreferredAdmissionRoute(dto.getPreferredAdmissionRoute());
        profile.setPreferredLocations(dto.getPreferredLocations());
        profile.setCareerInterests(dto.getCareerInterests());
        profile.getUser().setAiConsentAccepted(dto.isAiConsentAccepted());
        auditService.record(email, "STUDENT", "UPDATE_PROFILE", "StudentProfile", profile.getId().toString(),
                "Updated profile and preferences.");
        return profileRepository.save(profile);
    }

    @Transactional(readOnly = true)
    public List<AcademicRecord> getAcademicRecords(StudentProfile profile) {
        return academicRecordRepository.findByStudentIdOrderByPassingYearDesc(profile.getId());
    }

    @Transactional
    public AcademicRecord addAcademicRecord(String email, AcademicRecordRequest req) {
        StudentProfile profile = getProfileByEmail(email);
        validateAcademicRecordRequest(req);

        AcademicRecord record = new AcademicRecord(
                profile,
                req.getBoardOrUniversity().trim(),
                req.getQualification().trim(),
                req.getPassingYear(),
                req.getGradingScale()
        );
        record.setOverallScore(req.getOverallScore());
        record.setMaxScore(req.getMaxScore());
        record.setRankValue(req.getRankValue());
        record.setResultStatus(req.getResultStatus());
        record.setProvenance(req.getProvenance());
        record.setConfirmedByStudent(req.isConfirmedByStudent());

        if (req.getSubjectMarks() != null) {
            for (SubjectMarkDto m : req.getSubjectMarks()) {
                if (m.getSubjectName() == null || m.getSubjectName().isBlank()) continue;
                if (m.getObtainedMarks() != null && (m.getObtainedMarks() < 0 || m.getObtainedMarks() > m.getMaxMarks())) {
                    throw new InvalidAcademicRecordException(
                            "Invalid marks for " + m.getSubjectName() + ": obtained marks must be between 0 and " + m.getMaxMarks());
                }
                SubjectMark mark = new SubjectMark(m.getSubjectName().trim(), m.getObtainedMarks(), m.getMaxMarks());
                mark.setGrade(m.getGrade());
                mark.setProvenance(req.getProvenance());
                record.addSubjectMark(mark);
            }
        }

        AcademicRecord saved = academicRecordRepository.save(record);
        auditService.record(email, "STUDENT", "ADD_ACADEMIC_RECORD", "AcademicRecord",
                saved.getId().toString(), saved.getQualification() + " (" + saved.getPassingYear() + ")");
        return saved;
    }

    private void validateAcademicRecordRequest(AcademicRecordRequest req) {
        if (req.getGradingScale() == GradingScale.PERCENTAGE && req.getOverallScore() != null) {
            double max = req.getMaxScore() != null && req.getMaxScore() > 0 ? req.getMaxScore() : 100.0;
            if (req.getOverallScore() < 0 || req.getOverallScore() > max) {
                throw new InvalidAcademicRecordException("Overall score must be between 0 and " + max + ".");
            }
        }
        if (req.getGradingScale() == GradingScale.CGPA_10 && req.getOverallScore() != null) {
            if (req.getOverallScore() < 0 || req.getOverallScore() > 10.0) {
                throw new InvalidAcademicRecordException("CGPA must be between 0 and 10.0.");
            }
        }
        if (req.getGradingScale() == GradingScale.RANK && req.getRankValue() != null && req.getRankValue() <= 0) {
            throw new InvalidAcademicRecordException("Rank must be a positive integer.");
        }
    }
}
