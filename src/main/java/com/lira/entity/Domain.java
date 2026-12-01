package com.lira.entity;

import jakarta.persistence.*;
import java.util.UUID;

@Entity
@Table(name = "domains")
public class Domain {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false, unique = true, length = 40)
    private String code;

    @Column(nullable = false, length = 120)
    private String name;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column(name = "key_subjects", length = 255)
    private String keySubjects;

    @Column(nullable = false)
    private boolean active = true;

    protected Domain() {
    }

    public Domain(String code, String name, String description, String keySubjects) {
        this.code = code;
        this.name = name;
        this.description = description;
        this.keySubjects = keySubjects;
    }

    public UUID getId() { return id; }
    public String getCode() { return code; }
    public void setCode(String code) { this.code = code; }
    public String getName() { return name; }
    public void setName(String name) { this.name = name; }
    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }
    public String getKeySubjects() { return keySubjects; }
    public void setKeySubjects(String keySubjects) { this.keySubjects = keySubjects; }
    public boolean isActive() { return active; }
    public void setActive(boolean active) { this.active = active; }
}
