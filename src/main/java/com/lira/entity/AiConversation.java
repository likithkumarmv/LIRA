package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "ai_conversations")
public class AiConversation {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false)
    private StudentProfile student;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @OneToMany(mappedBy = "conversation", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("createdAt ASC")
    private List<AiMessage> messages = new ArrayList<>();

    protected AiConversation() {
    }

    public AiConversation(StudentProfile student) {
        this.student = student;
    }

    @PrePersist
    protected void onCreate() {
        this.createdAt = Instant.now();
    }

    public void addMessage(String sender, String content) {
        messages.add(new AiMessage(this, sender, content));
    }

    public UUID getId() { return id; }
    public StudentProfile getStudent() { return student; }
    public Instant getCreatedAt() { return createdAt; }
    public List<AiMessage> getMessages() { return Collections.unmodifiableList(messages); }
}
