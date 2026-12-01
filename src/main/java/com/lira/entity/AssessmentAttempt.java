package com.lira.entity;

import com.lira.enums.AttemptStatus;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "assessment_attempts")
public class AssessmentAttempt {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "assessment_id", nullable = false)
    private Assessment assessment;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false)
    private StudentProfile student;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 30)
    private AttemptStatus status = AttemptStatus.IN_PROGRESS;

    @Column(name = "idempotency_key", unique = true, length = 100)
    private String idempotencyKey;

    @Column(name = "started_at", nullable = false, updatable = false)
    private Instant startedAt;

    @Column(name = "submitted_at")
    private Instant submittedAt;

    @OneToMany(mappedBy = "attempt", cascade = CascadeType.ALL, orphanRemoval = true)
    private List<Answer> answers = new ArrayList<>();

    protected AssessmentAttempt() {
    }

    public AssessmentAttempt(Assessment assessment, StudentProfile student, String idempotencyKey) {
        this.assessment = assessment;
        this.student = student;
        this.idempotencyKey = idempotencyKey;
    }

    @PrePersist
    protected void onCreate() {
        this.startedAt = Instant.now();
    }

    public void markSubmitted() {
        this.status = AttemptStatus.SUBMITTED;
        this.submittedAt = Instant.now();
    }

    public void addOrUpdateAnswer(Question question, String selectedOption) {
        for (Answer answer : answers) {
            if (answer.getQuestion().getId().equals(question.getId())) {
                answer.setSelectedOption(selectedOption);
                return;
            }
        }
        answers.add(new Answer(this, question, selectedOption));
    }

    public UUID getId() { return id; }
    public Assessment getAssessment() { return assessment; }
    public StudentProfile getStudent() { return student; }
    public AttemptStatus getStatus() { return status; }
    public String getIdempotencyKey() { return idempotencyKey; }
    public Instant getStartedAt() { return startedAt; }
    public Instant getSubmittedAt() { return submittedAt; }
    public List<Answer> getAnswers() { return Collections.unmodifiableList(answers); }
}
