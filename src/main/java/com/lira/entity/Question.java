package com.lira.entity;

import jakarta.persistence.*;
import java.util.UUID;

@Entity
@Table(name = "questions")
public class Question {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "assessment_id", nullable = false)
    private Assessment assessment;

    @ManyToOne(optional = false, fetch = FetchType.EAGER)
    @JoinColumn(name = "domain_id", nullable = false)
    private Domain domain;

    @Column(name = "section_name", nullable = false, length = 100)
    private String sectionName;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String prompt;

    @Column(name = "option_a", nullable = false, length = 300)
    private String optionA;

    @Column(name = "option_b", nullable = false, length = 300)
    private String optionB;

    @Column(name = "option_c", nullable = false, length = 300)
    private String optionC;

    @Column(name = "option_d", nullable = false, length = 300)
    private String optionD;

    @Column(name = "correct_option", nullable = false, length = 1)
    private String correctOption;

    @Column(nullable = false)
    private int marks = 1;

    @Column(name = "display_order", nullable = false)
    private int displayOrder = 1;

    protected Question() {
    }

    public Question(Domain domain, String sectionName, String prompt,
                    String optionA, String optionB, String optionC, String optionD,
                    String correctOption, int marks, int displayOrder) {
        this.domain = domain;
        this.sectionName = sectionName;
        this.prompt = prompt;
        this.optionA = optionA;
        this.optionB = optionB;
        this.optionC = optionC;
        this.optionD = optionD;
        this.correctOption = correctOption;
        this.marks = marks;
        this.displayOrder = displayOrder;
    }

    public UUID getId() { return id; }
    public Assessment getAssessment() { return assessment; }
    void setAssessment(Assessment assessment) { this.assessment = assessment; }
    public Domain getDomain() { return domain; }
    public String getSectionName() { return sectionName; }
    public String getPrompt() { return prompt; }
    public String getOptionA() { return optionA; }
    public String getOptionB() { return optionB; }
    public String getOptionC() { return optionC; }
    public String getOptionD() { return optionD; }
    public String getCorrectOption() { return correctOption; }
    public int getMarks() { return marks; }
    public int getDisplayOrder() { return displayOrder; }
}
