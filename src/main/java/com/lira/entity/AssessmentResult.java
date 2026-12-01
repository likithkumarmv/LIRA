package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "assessment_results")
public class AssessmentResult {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @OneToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "attempt_id", nullable = false, unique = true)
    private AssessmentAttempt attempt;

    @Column(name = "total_score", nullable = false)
    private double totalScore;

    @Column(name = "max_score", nullable = false)
    private double maxScore;

    @Column(nullable = false)
    private double percentage;

    @Column(name = "domain_scores_json", nullable = false, columnDefinition = "TEXT")
    private String domainScoresJson;

    @Column(name = "strengths_summary", nullable = false, columnDefinition = "TEXT")
    private String strengthsSummary;

    @Column(name = "improvement_areas", nullable = false, columnDefinition = "TEXT")
    private String improvementAreas;

    @Column(name = "calculated_at", nullable = false, updatable = false)
    private Instant calculatedAt;

    protected AssessmentResult() {
    }

    public AssessmentResult(AssessmentAttempt attempt, double totalScore, double maxScore, double percentage,
                            String domainScoresJson, String strengthsSummary, String improvementAreas) {
        this.attempt = attempt;
        this.totalScore = totalScore;
        this.maxScore = maxScore;
        this.percentage = percentage;
        this.domainScoresJson = domainScoresJson;
        this.strengthsSummary = strengthsSummary;
        this.improvementAreas = improvementAreas;
    }

    @PrePersist
    protected void onCreate() {
        this.calculatedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public AssessmentAttempt getAttempt() { return attempt; }
    public double getTotalScore() { return totalScore; }
    public double getMaxScore() { return maxScore; }
    public double getPercentage() { return percentage; }
    public String getDomainScoresJson() { return domainScoresJson; }
    public String getStrengthsSummary() { return strengthsSummary; }
    public String getImprovementAreas() { return improvementAreas; }
    public Instant getCalculatedAt() { return calculatedAt; }
}
