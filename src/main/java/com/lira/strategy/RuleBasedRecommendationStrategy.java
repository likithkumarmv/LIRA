package com.lira.strategy;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.lira.entity.*;
import com.lira.enums.EligibilityStatus;
import com.lira.enums.StrengthAlignment;
import org.springframework.stereotype.Component;

import java.util.*;

@Component
public class RuleBasedRecommendationStrategy implements RecommendationStrategy {

    private final EligibilityRule eligibilityRule;
    private final CutoffComparisonHelper cutoffHelper;
    private final ObjectMapper objectMapper;

    public RuleBasedRecommendationStrategy(EligibilityRule eligibilityRule,
                                           CutoffComparisonHelper cutoffHelper,
                                           ObjectMapper objectMapper) {
        this.eligibilityRule = eligibilityRule;
        this.cutoffHelper = cutoffHelper;
        this.objectMapper = objectMapper;
    }

    @Override
    public Recommendation generate(StudentProfile student,
                                   List<AcademicRecord> academicRecords,
                                   AssessmentResult latestAssessment,
                                   List<Course> courses,
                                   List<CutoffRecord> activeCutoffs,
                                   String rulesetVersion,
                                   String cutoffDatasetVersion) {
        Recommendation recommendation = new Recommendation(student, rulesetVersion, cutoffDatasetVersion);
        Map<String, Double> domainScores = parseDomainScores(latestAssessment);

        AcademicRecord confirmedRecord = academicRecords.stream()
                .filter(AcademicRecord::isConfirmedByStudent)
                .findFirst()
                .orElse(null);

        Double academicPct = confirmedRecord != null ? confirmedRecord.normalizedPercentage() : null;

        for (Course course : courses) {
            EligibilityRule.EligibilityEvaluation eligibility = eligibilityRule.evaluate(course, academicRecords);
            double domainScore = domainScores.getOrDefault(course.getDomain().getCode(), -1.0);
            double interestBonus = matchesInterest(student, course) ? 10.0 : 0.0;

            double suitability = computeSuitability(academicPct, domainScore, interestBonus);
            StrengthAlignment alignment = classifyAlignment(suitability, domainScore);

            CutoffComparisonHelper.ComparisonOutcome cutoffOutcome = cutoffHelper.compare(
                    course.getId(), student.getCategoryQuota(), confirmedRecord, activeCutoffs);

            List<String> missingNotes = new ArrayList<>();
            if (eligibility.missingDataNotes() != null) {
                missingNotes.add(eligibility.missingDataNotes());
            }
            if (domainScore < 0) {
                missingNotes.add("Assessment score for domain " + course.getDomain().getName() + " is not available yet.");
            }

            String explanation = buildExplanation(course, eligibility, domainScore, interestBonus, academicPct);

            RecommendationItem item = new RecommendationItem(
                    course,
                    eligibility.status(),
                    alignment,
                    Math.round(suitability * 10.0) / 10.0,
                    cutoffOutcome.result(),
                    cutoffOutcome.context(),
                    explanation,
                    missingNotes.isEmpty() ? null : String.join(" ", missingNotes)
            );
            recommendation.addItem(item);
        }

        return recommendation;
    }

    private double computeSuitability(Double academicPct, double domainScore, double interestBonus) {
        double weightSum = 0.0;
        double scoreSum = 0.0;
        if (academicPct != null) {
            scoreSum += academicPct * 0.45;
            weightSum += 0.45;
        }
        if (domainScore >= 0) {
            scoreSum += domainScore * 0.45;
            weightSum += 0.45;
        }
        double base = weightSum > 0 ? (scoreSum / weightSum) * 0.90 : 50.0;
        return Math.min(100.0, base + interestBonus);
    }

    private StrengthAlignment classifyAlignment(double suitability, double domainScore) {
        if (domainScore >= 70.0 || suitability >= 75.0) return StrengthAlignment.STRONG;
        if (domainScore >= 45.0 || suitability >= 55.0) return StrengthAlignment.MODERATE;
        return StrengthAlignment.DEVELOPING;
    }

    private boolean matchesInterest(StudentProfile student, Course course) {
        if (student.getCareerInterests() == null || student.getCareerInterests().isBlank()) return false;
        String interests = student.getCareerInterests().toLowerCase();
        return interests.contains(course.getDomain().getName().toLowerCase())
                || interests.contains(course.getDomain().getCode().toLowerCase())
                || interests.contains(course.getName().toLowerCase());
    }

    private String buildExplanation(Course course,
                                    EligibilityRule.EligibilityEvaluation eligibility,
                                    double domainScore,
                                    double interestBonus,
                                    Double academicPct) {
        StringBuilder sb = new StringBuilder();
        sb.append("Eligibility: ").append(eligibility.reason()).append(" ");
        if (domainScore >= 0) {
            sb.append(String.format("Domain assessment (%s): %.1f%%. ", course.getDomain().getName(), domainScore));
        }
        if (academicPct != null) {
            sb.append(String.format("Confirmed academic score: %.1f%%. ", academicPct));
        }
        if (interestBonus > 0) {
            sb.append("Matches your declared career interests. ");
        }
        sb.append("Source verified: ").append(course.getLastVerifiedAt()).append(".");
        return sb.toString();
    }

    private Map<String, Double> parseDomainScores(AssessmentResult result) {
        if (result == null || result.getDomainScoresJson() == null) {
            return Map.of();
        }
        try {
            return objectMapper.readValue(result.getDomainScoresJson(), new TypeReference<>() {});
        } catch (Exception e) {
            return Map.of();
        }
    }
}
