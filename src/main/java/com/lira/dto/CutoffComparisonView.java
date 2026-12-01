package com.lira.dto;

import com.lira.enums.CutoffComparisonResult;
import com.lira.enums.ScoreType;

public record CutoffComparisonView(
        String collegeName,
        String courseName,
        int cutoffYear,
        String roundName,
        String categoryQuota,
        ScoreType scoreType,
        double cutoffValue,
        Double studentValue,
        CutoffComparisonResult comparisonResult,
        String sourceReference,
        String disclaimer
) {
}
