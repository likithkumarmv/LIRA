package com.lira.enums;

public enum EligibilityStatus {
    MEETS("Meets"),
    DOES_NOT_MEET("Does not meet"),
    CANNOT_DETERMINE("Cannot determine");

    private final String label;

    EligibilityStatus(String label) {
        this.label = label;
    }

    public String getLabel() {
        return label;
    }
}
