package com.lira.entity;

import jakarta.persistence.*;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "courses")
public class Course {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "college_id", nullable = false)
    private College college;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "domain_id", nullable = false)
    private Domain domain;

    @Column(nullable = false, length = 50)
    private String code;

    @Column(nullable = false, length = 180)
    private String name;

    @Column(name = "degree_level", nullable = false, length = 50)
    private String degreeLevel;

    @Column(name = "admission_route", nullable = false, length = 80)
    private String admissionRoute;

    @Column(name = "min_percentage")
    private Double minPercentage;

    @Column(name = "required_subjects", length = 255)
    private String requiredSubjects;

    @Column(name = "annual_fee_inr")
    private Integer annualFeeInr;

    @Column(name = "fee_verified", nullable = false)
    private boolean feeVerified = false;

    @Column(name = "official_course_url", length = 300)
    private String officialCourseUrl;

    @Column(name = "last_verified_at", nullable = false)
    private LocalDate lastVerifiedAt;

    protected Course() {
    }

    public Course(College college, Domain domain, String code, String name, String degreeLevel,
                  String admissionRoute, Double minPercentage, String requiredSubjects,
                  Integer annualFeeInr, boolean feeVerified, String officialCourseUrl, LocalDate lastVerifiedAt) {
        this.college = college;
        this.domain = domain;
        this.code = code;
        this.name = name;
        this.degreeLevel = degreeLevel;
        this.admissionRoute = admissionRoute;
        this.minPercentage = minPercentage;
        this.requiredSubjects = requiredSubjects;
        this.annualFeeInr = annualFeeInr;
        this.feeVerified = feeVerified;
        this.officialCourseUrl = officialCourseUrl;
        this.lastVerifiedAt = lastVerifiedAt;
    }

    public UUID getId() { return id; }
    public College getCollege() { return college; }
    public Domain getDomain() { return domain; }
    public String getCode() { return code; }
    public String getName() { return name; }
    public String getDegreeLevel() { return degreeLevel; }
    public String getAdmissionRoute() { return admissionRoute; }
    public Double getMinPercentage() { return minPercentage; }
    public String getRequiredSubjects() { return requiredSubjects; }
    public Integer getAnnualFeeInr() { return annualFeeInr; }
    public boolean isFeeVerified() { return feeVerified; }
    public String getOfficialCourseUrl() { return officialCourseUrl; }
    public LocalDate getLastVerifiedAt() { return lastVerifiedAt; }
}
