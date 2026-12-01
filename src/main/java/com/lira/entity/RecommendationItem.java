package com.lira.entity;

import com.lira.enums.CutoffComparisonResult;
import com.lira.enums.EligibilityStatus;
import com.lira.enums.StrengthAlignment;
import jakarta.persistence.*;
import java.util.UUID;

@Entity
@Table(name = "recommendation_items")
public class RecommendationItem {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "recommendation_id", nullable = false)
    private Recommendation recommendation;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "course_id", nullable = false)
    private Course course;

    @Enumerated(EnumType.STRING)
    @Column(name = "eligibility_status", nullable = false, length = 30)
    private EligibilityStatus eligibilityStatus;

    @Enumerated(EnumType.STRING)
    @Column(name = "strength_alignment", nullable = false, length = 30)
    private StrengthAlignment strengthAlignment;

    @Column(name = "suitability_score", nullable = false)
    private double suitabilityScore;

    @Enumerated(EnumType.STRING)
    @Column(name = "cutoff_comparison", nullable = false, length = 30)
    private CutoffComparisonResult cutoffComparison;

    @Column(name = "cutoff_context", columnDefinition = "TEXT")
    private String cutoffContext;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String explanation;

    @Column(name = "missing_data_notes", columnDefinition = "TEXT")
    private String missingDataNotes;

    protected RecommendationItem() {
    }

    public RecommendationItem(Course course, EligibilityStatus eligibilityStatus,
                              StrengthAlignment strengthAlignment, double suitabilityScore,
                              CutoffComparisonResult cutoffComparison, String cutoffContext,
                              String explanation, String missingDataNotes) {
        this.course = course;
        this.eligibilityStatus = eligibilityStatus;
        this.strengthAlignment = strengthAlignment;
        this.suitabilityScore = suitabilityScore;
        this.cutoffComparison = cutoffComparison;
        this.cutoffContext = cutoffContext;
        this.explanation = explanation;
        this.missingDataNotes = missingDataNotes;
    }

    public UUID getId() { return id; }
    public Recommendation getRecommendation() { return recommendation; }
    void setRecommendation(Recommendation recommendation) { this.recommendation = recommendation; }
    public Course getCourse() { return course; }
    public EligibilityStatus getEligibilityStatus() { return eligibilityStatus; }
    public StrengthAlignment getStrengthAlignment() { return strengthAlignment; }
    public double getSuitabilityScore() { return suitabilityScore; }
    public CutoffComparisonResult getCutoffComparison() { return cutoffComparison; }
    public String getCutoffContext() { return cutoffContext; }
    public String getExplanation() { return explanation; }
    public String getMissingDataNotes() { return missingDataNotes; }
}
