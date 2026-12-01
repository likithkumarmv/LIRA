package com.lira.enums;

public enum StrengthAlignment {
    STRONG("Strong"),
    MODERATE("Moderate"),
    DEVELOPING("Developing");

    private final String label;

    StrengthAlignment(String label) {
        this.label = label;
    }

    public String getLabel() {
        return label;
    }
}
