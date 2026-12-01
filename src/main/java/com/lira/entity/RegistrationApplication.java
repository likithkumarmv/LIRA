package com.lira.entity;

import com.lira.enums.RegistrationStatus;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "registration_applications")
public class RegistrationApplication {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false)
    private StudentProfile student;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "course_id", nullable = false)
    private Course course;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 40)
    private RegistrationStatus status = RegistrationStatus.DRAFT;

    @Column(name = "student_confirmed_submission", nullable = false)
    private boolean studentConfirmedSubmission = false;

    @Column(name = "official_portal_url", length = 300)
    private String officialPortalUrl;

    @Column(name = "counsellor_notes", columnDefinition = "TEXT")
    private String counsellorNotes;

    @OneToMany(mappedBy = "application", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<RegistrationTask> tasks = new ArrayList<>();

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    protected RegistrationApplication() {
    }

    public RegistrationApplication(StudentProfile student, Course course, String officialPortalUrl) {
        this.student = student;
        this.course = course;
        this.officialPortalUrl = officialPortalUrl;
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

    public void addTask(RegistrationTask task) {
        tasks.add(task);
        task.setApplication(this);
    }

    public int getCompletionPercentage() {
        if (tasks.isEmpty()) return 0;
        long done = tasks.stream().filter(RegistrationTask::isCompleted).count();
        return (int) Math.round((done * 100.0) / tasks.size());
    }

    public UUID getId() { return id; }
    public StudentProfile getStudent() { return student; }
    public Course getCourse() { return course; }
    public RegistrationStatus getStatus() { return status; }
    public void setStatus(RegistrationStatus status) { this.status = status; }
    public boolean isStudentConfirmedSubmission() { return studentConfirmedSubmission; }
    public void setStudentConfirmedSubmission(boolean studentConfirmedSubmission) { this.studentConfirmedSubmission = studentConfirmedSubmission; }
    public String getOfficialPortalUrl() { return officialPortalUrl; }
    public String getCounsellorNotes() { return counsellorNotes; }
    public void setCounsellorNotes(String counsellorNotes) { this.counsellorNotes = counsellorNotes; }
    public List<RegistrationTask> getTasks() { return Collections.unmodifiableList(tasks); }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }
}
