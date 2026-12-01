package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "registration_tasks")
public class RegistrationTask {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "application_id", nullable = false)
    private RegistrationApplication application;

    @Column(nullable = false, length = 180)
    private String title;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column(nullable = false)
    private boolean required = true;

    @Column(nullable = false)
    private boolean completed = false;

    @Column(name = "due_date")
    private LocalDate dueDate;

    @Column(name = "completed_at")
    private Instant completedAt;

    protected RegistrationTask() {
    }

    public RegistrationTask(String title, String description, boolean required, LocalDate dueDate) {
        this.title = title;
        this.description = description;
        this.required = required;
        this.dueDate = dueDate;
    }

    public void markCompleted() {
        this.completed = true;
        this.completedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public RegistrationApplication getApplication() { return application; }
    void setApplication(RegistrationApplication application) { this.application = application; }
    public String getTitle() { return title; }
    public String getDescription() { return description; }
    public boolean isRequired() { return required; }
    public boolean isCompleted() { return completed; }
    public LocalDate getDueDate() { return dueDate; }
    public Instant getCompletedAt() { return completedAt; }
}
