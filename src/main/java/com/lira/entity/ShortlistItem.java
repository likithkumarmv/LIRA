package com.lira.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "shortlist_items", uniqueConstraints = @UniqueConstraint(columnNames = {"shortlist_id", "course_id"}))
public class ShortlistItem {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "shortlist_id", nullable = false)
    private Shortlist shortlist;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "course_id", nullable = false)
    private Course course;

    @Column(name = "priority_order", nullable = false)
    private int priorityOrder;

    @Column(length = 500)
    private String notes;

    @Column(name = "added_at", nullable = false, updatable = false)
    private Instant addedAt;

    protected ShortlistItem() {
    }

    public ShortlistItem(Shortlist shortlist, Course course, int priorityOrder, String notes) {
        this.shortlist = shortlist;
        this.course = course;
        this.priorityOrder = priorityOrder;
        this.notes = notes;
    }

    @PrePersist
    protected void onCreate() {
        this.addedAt = Instant.now();
    }

    public UUID getId() { return id; }
    public Shortlist getShortlist() { return shortlist; }
    public Course getCourse() { return course; }
    public int getPriorityOrder() { return priorityOrder; }
    public String getNotes() { return notes; }
    public Instant getAddedAt() { return addedAt; }
}
