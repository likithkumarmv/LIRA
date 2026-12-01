package com.lira.dto;

public class SubjectMarkDto {
    private String subjectName;
    private Double obtainedMarks;
    private double maxMarks = 100.0;
    private String grade;

    public SubjectMarkDto() {
    }

    public SubjectMarkDto(String subjectName, Double obtainedMarks, double maxMarks) {
        this.subjectName = subjectName;
        this.obtainedMarks = obtainedMarks;
        this.maxMarks = maxMarks;
    }

    public String getSubjectName() { return subjectName; }
    public void setSubjectName(String subjectName) { this.subjectName = subjectName; }
    public Double getObtainedMarks() { return obtainedMarks; }
    public void setObtainedMarks(Double obtainedMarks) { this.obtainedMarks = obtainedMarks; }
    public double getMaxMarks() { return maxMarks; }
    public void setMaxMarks(double maxMarks) { this.maxMarks = maxMarks; }
    public String getGrade() { return grade; }
    public void setGrade(String grade) { this.grade = grade; }
}
