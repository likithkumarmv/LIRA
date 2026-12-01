package com.lira.strategy;

import com.lira.entity.AssessmentAttempt;
import com.lira.entity.AssessmentResult;

public interface AssessmentScoringStrategy {
    AssessmentResult score(AssessmentAttempt attempt);
}
