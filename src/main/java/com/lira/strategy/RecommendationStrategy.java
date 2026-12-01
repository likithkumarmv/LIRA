package com.lira.strategy;

import com.lira.entity.*;

import java.util.List;

public interface RecommendationStrategy {
    Recommendation generate(StudentProfile student,
                            List<AcademicRecord> academicRecords,
                            AssessmentResult latestAssessment,
                            List<Course> courses,
                            List<CutoffRecord> activeCutoffs,
                            String rulesetVersion,
                            String cutoffDatasetVersion);
}
