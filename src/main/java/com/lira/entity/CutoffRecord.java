package com.lira.entity;

import com.lira.enums.ScoreType;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "cutoff_records")
public class CutoffRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "dataset_id", nullable = false)
    private CutoffDataset dataset;

    @Column(name = "cutoff_year", nullable = false)
    private int cutoffYear;

    @Column(name = "admission_authority", nullable = false, length = 120)
    private String admissionAuthority;

    @Column(name = "round_name", nullable = false, length = 60)
    private String roundName;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "college_id", nullable = false)
    private College college;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "course_id", nullable = false)
    private Course course;

    @Column(name = "category_quota", nullable = false, length = 50)
    private String categoryQuota;

    @Enumerated(EnumType.STRING)
    @Column(name = "score_type", nullable = false, length = 30)
    private ScoreType scoreType;

    @Column(name = "cutoff_value", nullable = false)
    private double cutoffValue;

    @Column(name = "source_reference", nullable = false, length = 200)
    private String sourceReference;

    @Column(name = "imported_at", nullable = false, updatable = false)
    private Instant importedAt;

    protected CutoffRecord() {
    }

    public CutoffRecord(CutoffDataset dataset, int cutoffYear, String admissionAuthority, String roundName,
                        College college, Course course, String categoryQuota, ScoreType scoreType,
                        double cutoffValue, String sourceReference) {
        this.dataset = dataset;
        this.cutoffYear = cutoffYear;
        this.admissionAuthority = admissionAuthority;
        this.roundName = roundName;
        this.college = college;
        this.course = course;
        this.categoryQuota = categoryQuota;
        this.scoreType = scoreType;
        this.cutoffValue = cutoffValue;
        this.sourceReference = sourceReference;
    }

    @PrePersist
    protected void onCreate() {
        this.importedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public CutoffDataset getDataset() { return dataset; }
    public int getCutoffYear() { return cutoffYear; }
    public String getAdmissionAuthority() { return admissionAuthority; }
    public String getRoundName() { return roundName; }
    public College getCollege() { return college; }
    public Course getCourse() { return course; }
    public String getCategoryQuota() { return categoryQuota; }
    public ScoreType getScoreType() { return scoreType; }
    public double getCutoffValue() { return cutoffValue; }
    public String getSourceReference() { return sourceReference; }
    public Instant getImportedAt() { return importedAt; }
}
