package com.lira.entity;

import com.lira.enums.DataProvenance;
import jakarta.persistence.*;
import java.util.UUID;

@Entity
@Table(name = "subject_marks")
public class SubjectMark {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "academic_record_id", nullable = false)
    private AcademicRecord academicRecord;

    @Column(name = "subject_name", nullable = false, length = 120)
    private String subjectName;

    @Column(name = "obtained_marks")
    private Double obtainedMarks;

    @Column(name = "max_marks", nullable = false)
    private double maxMarks = 100.0;

    @Column(length = 20)
    private String grade;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 30)
    private DataProvenance provenance = DataProvenance.SELF_DECLARED;

    protected SubjectMark() {
    }

    public SubjectMark(String subjectName, Double obtainedMarks, double maxMarks) {
        this.subjectName = subjectName;
        this.obtainedMarks = obtainedMarks;
        this.maxMarks = maxMarks;
    }

    public Double percentage() {
        if (obtainedMarks == null || maxMarks <= 0) {
            return null;
        }
        return (obtainedMarks / maxMarks) * 100.0;
    }

    public UUID getId() { return id; }
    public AcademicRecord getAcademicRecord() { return academicRecord; }
    void setAcademicRecord(AcademicRecord academicRecord) { this.academicRecord = academicRecord; }
    public String getSubjectName() { return subjectName; }
    public void setSubjectName(String subjectName) { this.subjectName = subjectName; }
    public Double getObtainedMarks() { return obtainedMarks; }
    public void setObtainedMarks(Double obtainedMarks) { this.obtainedMarks = obtainedMarks; }
    public double getMaxMarks() { return maxMarks; }
    public void setMaxMarks(double maxMarks) { this.maxMarks = maxMarks; }
    public String getGrade() { return grade; }
    public void setGrade(String grade) { this.grade = grade; }
    public DataProvenance getProvenance() { return provenance; }
    public void setProvenance(DataProvenance provenance) { this.provenance = provenance; }
}
