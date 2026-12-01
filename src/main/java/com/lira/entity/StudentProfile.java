package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "student_profiles")
public class StudentProfile {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @OneToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", nullable = false, unique = true)
    private User user;

    @Column(length = 30)
    private String phone;

    @Column(name = "date_of_birth")
    private LocalDate dateOfBirth;

    @Column(length = 100)
    private String city;

    @Column(length = 100)
    private String state;

    @Column(name = "category_quota", nullable = false, length = 50)
    private String categoryQuota = "GENERAL";

    @Column(name = "preferred_admission_route", length = 80)
    private String preferredAdmissionRoute = "UG_ENGINEERING";

    @Column(name = "preferred_locations", length = 255)
    private String preferredLocations;

    @Column(name = "career_interests", columnDefinition = "TEXT")
    private String careerInterests;

    @Column(name = "privacy_notice_version", length = 30)
    private String privacyNoticeVersion;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    protected StudentProfile() {
    }

    public StudentProfile(User user) {
        this.user = user;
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

    public int calculateCompletionPercentage() {
        int filled = 0;
        int total = 7;
        if (phone != null && !phone.isBlank()) filled++;
        if (dateOfBirth != null) filled++;
        if (city != null && !city.isBlank()) filled++;
        if (state != null && !state.isBlank()) filled++;
        if (categoryQuota != null && !categoryQuota.isBlank()) filled++;
        if (preferredAdmissionRoute != null && !preferredAdmissionRoute.isBlank()) filled++;
        if (careerInterests != null && !careerInterests.isBlank()) filled++;
        return (int) Math.round((filled * 100.0) / total);
    }

    public UUID getId() { return id; }
    public User getUser() { return user; }
    public String getPhone() { return phone; }
    public void setPhone(String phone) { this.phone = phone; }
    public LocalDate getDateOfBirth() { return dateOfBirth; }
    public void setDateOfBirth(LocalDate dateOfBirth) { this.dateOfBirth = dateOfBirth; }
    public String getCity() { return city; }
    public void setCity(String city) { this.city = city; }
    public String getState() { return state; }
    public void setState(String state) { this.state = state; }
    public String getCategoryQuota() { return categoryQuota; }
    public void setCategoryQuota(String categoryQuota) { this.categoryQuota = categoryQuota; }
    public String getPreferredAdmissionRoute() { return preferredAdmissionRoute; }
    public void setPreferredAdmissionRoute(String preferredAdmissionRoute) { this.preferredAdmissionRoute = preferredAdmissionRoute; }
    public String getPreferredLocations() { return preferredLocations; }
    public void setPreferredLocations(String preferredLocations) { this.preferredLocations = preferredLocations; }
    public String getCareerInterests() { return careerInterests; }
    public void setCareerInterests(String careerInterests) { this.careerInterests = careerInterests; }
    public String getPrivacyNoticeVersion() { return privacyNoticeVersion; }
    public void setPrivacyNoticeVersion(String privacyNoticeVersion) { this.privacyNoticeVersion = privacyNoticeVersion; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
