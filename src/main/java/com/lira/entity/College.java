package com.lira.entity;

import com.lira.enums.InstitutionType;
import jakarta.persistence.*;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "colleges")
public class College {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false, unique = true, length = 40)
    private String code;

    @Column(nullable = false, length = 200)
    private String name;

    @Column(length = 120)
    private String campus;

    @Column(nullable = false, length = 100)
    private String city;

    @Column(nullable = false, length = 100)
    private String state;

    @Enumerated(EnumType.STRING)
    @Column(name = "institution_type", nullable = false, length = 50)
    private InstitutionType institutionType;

    @Column(name = "admission_authority", nullable = false, length = 120)
    private String admissionAuthority;

    @Column(name = "official_website", nullable = false, length = 300)
    private String officialWebsite;

    @Column(name = "source_reference", nullable = false, length = 200)
    private String sourceReference;

    @Column(name = "last_verified_at", nullable = false)
    private LocalDate lastVerifiedAt;

    protected College() {
    }

    public College(String code, String name, String campus, String city, String state,
                   InstitutionType institutionType, String admissionAuthority,
                   String officialWebsite, String sourceReference, LocalDate lastVerifiedAt) {
        this.code = code;
        this.name = name;
        this.campus = campus;
        this.city = city;
        this.state = state;
        this.institutionType = institutionType;
        this.admissionAuthority = admissionAuthority;
        this.officialWebsite = officialWebsite;
        this.sourceReference = sourceReference;
        this.lastVerifiedAt = lastVerifiedAt;
    }

    public UUID getId() { return id; }
    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }
    public String getName() { return name; }
    public void setName(String name) { this.name = name; }
    public String getCampus() { return campus; }
    public void setCampus(String campus) { this.campus = campus; }
    public String getCity() { return city; }
    public void setCity(String city) { this.city = city; }
    public String getState() { return state; }
    public void setState(String state) { this.state = state; }
    public InstitutionType getInstitutionType() { return institutionType; }
    public void setInstitutionType(InstitutionType institutionType) { this.institutionType = institutionType; }
    public String getAdmissionAuthority() { return admissionAuthority; }
    public void setAdmissionAuthority(String admissionAuthority) { this.admissionAuthority = admissionAuthority; }
    public String getOfficialWebsite() { return officialWebsite; }
    public void setOfficialWebsite(String officialWebsite) { this.officialWebsite = officialWebsite; }
    public String getSourceReference() { return sourceReference; }
    public void setSourceReference(String sourceReference) { this.sourceReference = sourceReference; }
    public LocalDate getLastVerifiedAt() { return lastVerifiedAt; }
    public void setLastVerifiedAt(LocalDate lastVerifiedAt) { this.lastVerifiedAt = lastVerifiedAt; }
}
