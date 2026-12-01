package com.lira.dto;

import com.lira.enums.DataProvenance;
import com.lira.enums.GradingScale;
import com.lira.enums.ResultStatus;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.ArrayList;
import java.util.List;

public class AcademicRecordRequest {

    @NotBlank(message = "Board or university is required")
    private String boardOrUniversity;

    @NotBlank(message = "Qualification is required")
    private String qualification;

    @Min(1980)
    @Max(2035)
    private int passingYear = 2026;

    @NotNull(message = "Grading scale is required")
    private GradingScale gradingScale = GradingScale.PERCENTAGE;

    private Double overallScore;
    private Double maxScore = 100.0;
    private Integer rankValue;

    @NotNull
    private ResultStatus resultStatus = ResultStatus.PASSED;

    private DataProvenance provenance = DataProvenance.SELF_DECLARED;
    private boolean confirmedByStudent = true;
    private List<SubjectMarkDto> subjectMarks = new ArrayList<>();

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
    public List<SubjectMarkDto> getSubjectMarks() { return subjectMarks; }
    public void setSubjectMarks(List<SubjectMarkDto> subjectMarks) { this.subjectMarks = subjectMarks; }
}
