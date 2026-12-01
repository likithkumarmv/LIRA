package com.lira.entity;

import com.lira.enums.DataProvenance;
import com.lira.enums.GradingScale;
import com.lira.enums.ResultStatus;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "academic_records")
public class AcademicRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false)
    private StudentProfile student;

    @Column(name = "board_or_university", nullable = false, length = 150)
    private String boardOrUniversity;

    @Column(nullable = false, length = 100)
    private String qualification;

    @Column(name = "passing_year", nullable = false)
    private int passingYear;

    @Enumerated(EnumType.STRING)
    @Column(name = "grading_scale", nullable = false, length = 40)
    private GradingScale gradingScale;

    @Column(name = "overall_score")
    private Double overallScore;

    @Column(name = "max_score")
    private Double maxScore;

    @Column(name = "rank_value")
    private Integer rankValue;

    @Enumerated(EnumType.STRING)
    @Column(name = "result_status", nullable = false, length = 30)
    private ResultStatus resultStatus = ResultStatus.PASSED;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 30)
    private DataProvenance provenance = DataProvenance.SELF_DECLARED;

    @Column(name = "confirmed_by_student", nullable = false)
    private boolean confirmedByStudent = false;

    @OneToMany(mappedBy = "academicRecord", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<SubjectMark> subjectMarks = new ArrayList<>();

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    protected AcademicRecord() {
    }

    public AcademicRecord(StudentProfile student, String boardOrUniversity, String qualification,
                          int passingYear, GradingScale gradingScale) {
        this.student = student;
        this.boardOrUniversity = boardOrUniversity;
        this.qualification = qualification;
        this.passingYear = passingYear;
        this.gradingScale = gradingScale;
    }

    @PrePersist
    protected void onCreate() {
        Instant now = Instant.now();
        this.createdAt = now;
        this.updatedAt = now;
    }

    @PreUpdate
    protected void onUpdate() {
        this.updatedAt = Instant.now();
    }

    public void addSubjectMark(SubjectMark mark) {
        subjectMarks.add(mark);
        mark.setAcademicRecord(this);
    }

    public Double normalizedPercentage() {
        if (overallScore == null) {
            return null;
        }
        return switch (gradingScale) {
            case PERCENTAGE -> (maxScore != null && maxScore > 0) ? (overallScore / maxScore) * 100.0 : overallScore;
            case CGPA_10 -> overallScore * 9.5;
            case RANK, GRADE -> null;
        };
    }

    public UUID getId() { return id; }
    public StudentProfile getStudent() { return student; }
    public String getBoardOrUniversity() { return boardOrUniversity; }
    public void setBoardOrUniversity(String boardOrUniversity) { this.boardOrUniversity = boardOrUniversity; }
    public String getQualification() { return qualification; }
    public void setQualification(String qualification) { this.qualification = qualification; }
    public int getPassingYear() { return passingYear; }
    public void setPassingYear(int passingYear) { this.passingYear = passingYear; }
    public GradingScale getGradingScale() { return gradingScale; }
    public void setGradingScale(GradingScale gradingScale) { this.gradingScale = gradingScale; }
    public Double getOverallScore() { return overallScore; }
    public void setOverallScore(Double overallScore) { this.overallScore = overallScore; }
    public Double getMaxScore() { return maxScore; }
    public void setMaxScore(Double maxScore) { this.maxScore = maxScore; }
    public Integer getRankValue() { return rankValue; }
    public void setRankValue(Integer rankValue) { this.rankValue = rankValue; }
    public ResultStatus getResultStatus() { return resultStatus; }
    public void setResultStatus(ResultStatus resultStatus) { this.resultStatus = resultStatus; }
    public DataProvenance getProvenance() { return provenance; }
    public void setProvenance(DataProvenance provenance) { this.provenance = provenance; }
    public boolean isConfirmedByStudent() { return confirmedByStudent; }
    public void setConfirmedByStudent(boolean confirmedByStudent) { this.confirmedByStudent = confirmedByStudent; }
    public List<SubjectMark> getSubjectMarks() { return Collections.unmodifiableList(subjectMarks); }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
