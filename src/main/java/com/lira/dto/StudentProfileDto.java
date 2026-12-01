package com.lira.dto;

import jakarta.validation.constraints.NotBlank;
import java.time.LocalDate;

public class StudentProfileDto {

    private String phone;
    private LocalDate dateOfBirth;
    private String city;
    private String state;

    @NotBlank(message = "Category / quota is required")
    private String categoryQuota = "GENERAL";

    private String preferredAdmissionRoute = "UG_ENGINEERING";
    private String preferredLocations;
    private String careerInterests;
    private boolean aiConsentAccepted;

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
    public boolean isAiConsentAccepted() { return aiConsentAccepted; }
    public void setAiConsentAccepted(boolean aiConsentAccepted) { this.aiConsentAccepted = aiConsentAccepted; }
}
