package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "cutoff_datasets")
public class CutoffDataset {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "version_label", nullable = false, unique = true, length = 60)
    private String versionLabel;

    @Column(name = "admission_authority", nullable = false, length = 120)
    private String admissionAuthority;

    @Column(name = "academic_year", nullable = false)
    private int academicYear;

    @Column(name = "source_name", nullable = false, length = 200)
    private String sourceName;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "imported_by")
    private User importedBy;

    @Column(name = "imported_at", nullable = false, updatable = false)
    private Instant importedAt;

    @Column(nullable = false)
    private boolean active = true;

    protected CutoffDataset() {
    }

    public CutoffDataset(String versionLabel, String admissionAuthority, int academicYear,
                         String sourceName, User importedBy) {
        this.versionLabel = versionLabel;
        this.admissionAuthority = admissionAuthority;
        this.academicYear = academicYear;
        this.sourceName = sourceName;
        this.importedBy = importedBy;
    }

    @PrePersist
    protected void onCreate() {
        this.importedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public String getVersionLabel() { return versionLabel; }
    public String getAdmissionAuthority() { return admissionAuthority; }
    public int getAcademicYear() { return academicYear; }
    public String getSourceName() { return sourceName; }
    public User getImportedBy() { return importedBy; }
    public Instant getImportedAt() { return importedAt; }
    public boolean isActive() { return active; }
    public void setActive(boolean active) { this.active = active; }
}
