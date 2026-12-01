package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "recommendations")
public class Recommendation {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false)
    private StudentProfile student;

    @Column(name = "ruleset_version", nullable = false, length = 40)
    private String rulesetVersion;

    @Column(name = "cutoff_dataset_version", length = 60)
    private String cutoffDatasetVersion;

    @Column(name = "generated_at", nullable = false, updatable = false)
    private Instant generatedAt;

    @OneToMany(mappedBy = "recommendation", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("suitabilityScore DESC")
    private List<RecommendationItem> items = new ArrayList<>();

    protected Recommendation() {
    }

    public Recommendation(StudentProfile student, String rulesetVersion, String cutoffDatasetVersion) {
        this.student = student;
        this.rulesetVersion = rulesetVersion;
        this.cutoffDatasetVersion = cutoffDatasetVersion;
    }

    @PrePersist
    protected void onCreate() {
        this.generatedAt = Instant.now();
    }

    public void addItem(RecommendationItem item) {
        items.add(item);
        item.setRecommendation(this);
    }

    public UUID getId() { return id; }
    public StudentProfile getStudent() { return student; }
    public String getRulesetVersion() { return rulesetVersion; }
    public String getCutoffDatasetVersion() { return cutoffDatasetVersion; }
    public Instant getGeneratedAt() { return generatedAt; }
    public List<RecommendationItem> getItems() { return Collections.unmodifiableList(items); }
}
