package com.lira.strategy;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.lira.entity.Answer;
import com.lira.entity.AssessmentAttempt;
import com.lira.entity.AssessmentResult;
import com.lira.entity.Question;
import org.springframework.stereotype.Component;

import java.util.*;
import java.util.stream.Collectors;

@Component
public class DeterministicAssessmentScoringStrategy implements AssessmentScoringStrategy {

    private final ObjectMapper objectMapper;

    public DeterministicAssessmentScoringStrategy(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    @Override
    public AssessmentResult score(AssessmentAttempt attempt) {
        List<Question> questions = attempt.getAssessment().getQuestions();
        Map<UUID, String> answersByQuestion = attempt.getAnswers().stream()
                .filter(a -> a.getSelectedOption() != null)
                .collect(Collectors.toMap(a -> a.getQuestion().getId(), Answer::getSelectedOption, (a, b) -> b));

        double totalScore = 0;
        double maxScore = 0;
        Map<String, double[]> domainTotals = new LinkedHashMap<>();

        for (Question q : questions) {
            String domainCode = q.getDomain().getCode();
            domainTotals.putIfAbsent(domainCode, new double[]{0.0, 0.0});
            domainTotals.get(domainCode)[1] += q.getMarks();
            maxScore += q.getMarks();

            String selected = answersByQuestion.get(q.getId());
            if (selected != null && selected.equalsIgnoreCase(q.getCorrectOption())) {
                totalScore += q.getMarks();
                domainTotals.get(domainCode)[0] += q.getMarks();
            }
        }

        double overallPercentage = maxScore > 0 ? Math.round((totalScore * 1000.0) / maxScore) / 10.0 : 0.0;
        Map<String, Double> domainPercentages = new LinkedHashMap<>();
        List<String> strengths = new ArrayList<>();
        List<String> improvements = new ArrayList<>();

        for (Map.Entry<String, double[]> entry : domainTotals.entrySet()) {
            double earned = entry.getValue()[0];
            double possible = entry.getValue()[1];
            double pct = possible > 0 ? Math.round((earned * 1000.0) / possible) / 10.0 : 0.0;
            domainPercentages.put(entry.getKey(), pct);
            if (pct >= 70.0) {
                strengths.add(entry.getKey() + " (" + pct + "%)");
            } else {
                improvements.add(entry.getKey() + " (" + pct + "%)");
            }
        }

        String strengthsSummary = strengths.isEmpty()
                ? "Developing baseline across all assessed sections. Review foundational concepts."
                : "Strong indicators in: " + String.join(", ", strengths) + ". Note: this reflects test performance, not a definitive limit on ability.";

        String improvementAreas = improvements.isEmpty()
                ? "Consistent performance across all assessed domains."
                : "Focus areas for practice: " + String.join(", ", improvements) + ".";

        String domainJson;
        try {
            domainJson = objectMapper.writeValueAsString(domainPercentages);
        } catch (JsonProcessingException e) {
            domainJson = "{}";
        }

        return new AssessmentResult(attempt, totalScore, maxScore, overallPercentage,
                domainJson, strengthsSummary, improvementAreas);
    }
}
