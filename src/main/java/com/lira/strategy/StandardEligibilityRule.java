package com.lira.strategy;

import com.lira.entity.AcademicRecord;
import com.lira.entity.Course;
import com.lira.entity.SubjectMark;
import com.lira.enums.EligibilityStatus;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

@Component
public class StandardEligibilityRule implements EligibilityRule {

    @Override
    public EligibilityEvaluation evaluate(Course course, List<AcademicRecord> academicRecords) {
        if (academicRecords == null || academicRecords.isEmpty()) {
            return new EligibilityEvaluation(
                    EligibilityStatus.CANNOT_DETERMINE,
                    "No confirmed academic record on file.",
                    "Add and confirm your latest qualifying marks card or academic record."
            );
        }

        AcademicRecord latestConfirmed = academicRecords.stream()
                .filter(AcademicRecord::isConfirmedByStudent)
                .findFirst()
                .orElse(null);

        if (latestConfirmed == null) {
            return new EligibilityEvaluation(
                    EligibilityStatus.CANNOT_DETERMINE,
                    "Academic records have not been confirmed by student.",
                    "Confirm your academic record before eligibility can be determined."
            );
        }

        Double studentPct = latestConfirmed.normalizedPercentage();
        if (studentPct == null) {
            return new EligibilityEvaluation(
                    EligibilityStatus.CANNOT_DETERMINE,
                    "Overall percentage could not be derived from grading scale " + latestConfirmed.getGradingScale() + ".",
                    "Provide a percentage or CGPA-10 academic record to check minimum percentage."
            );
        }

        List<String> missingSubjects = new ArrayList<>();
        if (course.getRequiredSubjects() != null && !course.getRequiredSubjects().isBlank()) {
            Set<String> studentSubjects = latestConfirmed.getSubjectMarks().stream()
                    .map(SubjectMark::getSubjectName)
                    .map(s -> s.trim().toLowerCase())
                    .collect(Collectors.toSet());

            if (studentSubjects.isEmpty()) {
                return new EligibilityEvaluation(
                        EligibilityStatus.CANNOT_DETERMINE,
                        "Subject-wise marks are not entered yet.",
                        "Enter subject marks for: " + course.getRequiredSubjects()
                );
            }

            List<String> required = Arrays.stream(course.getRequiredSubjects().split(","))
                    .map(String::trim)
                    .filter(s -> !s.isEmpty())
                    .toList();
            for (String req : required) {
                if (!studentSubjects.contains(req.toLowerCase())) {
                    missingSubjects.add(req);
                }
            }
        }

        if (!missingSubjects.isEmpty()) {
            return new EligibilityEvaluation(
                    EligibilityStatus.CANNOT_DETERMINE,
                    "Missing subject data for prerequisite check: " + String.join(", ", missingSubjects),
                    "Add marks for " + String.join(", ", missingSubjects) + " if studied (missing data is not treated as low marks)."
            );
        }

        if (course.getMinPercentage() != null && studentPct < course.getMinPercentage()) {
            return new EligibilityEvaluation(
                    EligibilityStatus.DOES_NOT_MEET,
                    String.format("Normalized score %.1f%% is below configured minimum %.1f%%.", studentPct, course.getMinPercentage()),
                    null
            );
        }

        return new EligibilityEvaluation(
                EligibilityStatus.MEETS,
                String.format("Meets minimum %.1f%% requirement with %.1f%% and required subjects.",
                        course.getMinPercentage() != null ? course.getMinPercentage() : 0.0, studentPct),
                null
        );
    }
}
