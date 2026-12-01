package com.lira.strategy;

import com.lira.entity.AcademicRecord;
import com.lira.entity.Course;
import com.lira.enums.EligibilityStatus;

import java.util.List;

public interface EligibilityRule {
    EligibilityEvaluation evaluate(Course course, List<AcademicRecord> academicRecords);

    record EligibilityEvaluation(EligibilityStatus status, String reason, String missingDataNotes) {}
}
