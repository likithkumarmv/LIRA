package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "shortlists")
public class Shortlist {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @OneToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "student_id", nullable = false, unique = true)
    private StudentProfile student;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @OneToMany(mappedBy = "shortlist", cascade = CascadeType.ALL, orphanRemoval = true)
    @OrderBy("priorityOrder ASC")
    private List<ShortlistItem> items = new ArrayList<>();

    protected Shortlist() {
    }

    public Shortlist(StudentProfile student) {
        this.student = student;
    }

    @PrePersist
    protected void onCreate() {
        this.createdAt = Instant.now();
    }

    public void addItem(Course course, String notes) {
        boolean exists = items.stream().anyMatch(i -> i.getCourse().getId().equals(course.getId()));
        if (!exists) {
            items.add(new ShortlistItem(this, course, items.size() + 1, notes));
        }
    }

    public void removeItemByCourseId(UUID courseId) {
        items.removeIf(i -> i.getCourse().getId().equals(courseId));
    }

    public UUID getId() { return id; }
    public StudentProfile getStudent() { return student; }
    public Instant getCreatedAt() { return createdAt; }
    public List<ShortlistItem> getItems() { return Collections.unmodifiableList(items); }
}
