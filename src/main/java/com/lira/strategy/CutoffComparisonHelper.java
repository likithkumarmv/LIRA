package com.lira.strategy;

import com.lira.entity.AcademicRecord;
import com.lira.entity.CutoffRecord;
import com.lira.enums.CutoffComparisonResult;
import com.lira.enums.GradingScale;
import com.lira.enums.ScoreType;
import org.springframework.stereotype.Component;

import java.util.Comparator;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/**
 * Shared deterministic helper for comparing a student's academic score/rank
 * against compatible historical cutoff records only.
 */
@Component
public class CutoffComparisonHelper {

    public static final String HISTORICAL_DISCLAIMER =
            "Historical cutoff data is for reference only and does not guarantee future admission.";

    public ComparisonOutcome compare(UUID courseId,
                                     String categoryQuota,
                                     AcademicRecord confirmedRecord,
                                     List<CutoffRecord> activeCutoffs) {
        if (confirmedRecord == null) {
            return new ComparisonOutcome(
                    CutoffComparisonResult.NO_COMPARABLE_RECORD,
                    null,
                    "No confirmed academic record available for cutoff comparison."
            );
        }

        ScoreType studentScoreType = mapToScoreType(confirmedRecord.getGradingScale());
        Double studentValue = extractComparableValue(confirmedRecord, studentScoreType);
        if (studentScoreType == null || studentValue == null) {
            return new ComparisonOutcome(
                    CutoffComparisonResult.NO_COMPARABLE_RECORD,
                    null,
                    "Student grading scale (" + confirmedRecord.getGradingScale() + ") has no comparable numeric score/rank."
            );
        }

        String quota = categoryQuota != null ? categoryQuota : "GENERAL";
        Optional<CutoffRecord> matched = activeCutoffs.stream()
                .filter(c -> Objects.equals(c.getCourse().getId(), courseId))
                .filter(c -> c.getCategoryQuota().equalsIgnoreCase(quota))
                .filter(c -> c.getScoreType() == studentScoreType)
                .max(Comparator.comparingInt(CutoffRecord::getCutoffYear)
                        .thenComparing(CutoffRecord::getRoundName));

        if (matched.isEmpty()) {
            return new ComparisonOutcome(
                    CutoffComparisonResult.NO_COMPARABLE_RECORD,
                    null,
                    "No comparable historical cutoff found for category " + quota + " and score type " + studentScoreType + "."
            );
        }

        CutoffRecord record = matched.get();
        CutoffComparisonResult result = evaluateMargin(studentScoreType, studentValue, record.getCutoffValue());
        String context = String.format(
                "Historical %d %s (%s, %s): Cutoff %.2f vs Your %.2f. Source: %s. %s",
                record.getCutoffYear(),
                record.getRoundName(),
                record.getCategoryQuota(),
                record.getScoreType(),
                record.getCutoffValue(),
                studentValue,
                record.getSourceReference(),
                HISTORICAL_DISCLAIMER
        );
        return new ComparisonOutcome(result, record, context);
    }

    private ScoreType mapToScoreType(GradingScale scale) {
        return switch (scale) {
            case PERCENTAGE -> ScoreType.PERCENTAGE;
            case CGPA_10 -> ScoreType.CGPA_10;
            case RANK -> ScoreType.RANK;
            case GRADE -> null;
        };
    }

    private Double extractComparableValue(AcademicRecord record, ScoreType scoreType) {
        if (scoreType == null) return null;
        if (scoreType == ScoreType.RANK) {
            return record.getRankValue() != null ? record.getRankValue().doubleValue() : null;
        }
        return scoreType == ScoreType.PERCENTAGE ? record.normalizedPercentage() : record.getOverallScore();
    }

    private CutoffComparisonResult evaluateMargin(ScoreType scoreType, double studentVal, double cutoffVal) {
        if (scoreType == ScoreType.RANK) {
            // Lower rank number is better
            if (studentVal <= cutoffVal * 0.90) return CutoffComparisonResult.ABOVE;
            if (studentVal <= cutoffVal * 1.10) return CutoffComparisonResult.NEAR;
            return CutoffComparisonResult.BELOW;
        }
        // Higher percentage / CGPA is better
        double nearMargin = scoreType == ScoreType.CGPA_10 ? 0.5 : 3.0;
        if (studentVal >= cutoffVal + nearMargin) return CutoffComparisonResult.ABOVE;
        if (studentVal >= cutoffVal - nearMargin) return CutoffComparisonResult.NEAR;
        return CutoffComparisonResult.BELOW;
    }

    public record ComparisonOutcome(
            CutoffComparisonResult result,
            CutoffRecord matchedRecord,
            String context
    ) {}
}