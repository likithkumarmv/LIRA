package com.lira.enums;

public enum CutoffComparisonResult {
    ABOVE("Above"),
    NEAR("Near"),
    BELOW("Below"),
    NO_COMPARABLE_RECORD("No comparable record");

    private final String label;

    CutoffComparisonResult(String label) {
        this.label = label;
    }

    public String getLabel() {
        return label;
    }
}
