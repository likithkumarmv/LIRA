package com.lira.dto;

import java.util.List;

public record CutoffImportReport(
        String versionLabel,
        int totalRows,
        int importedRows,
        int rejectedRows,
        List<String> errors
) {
}
