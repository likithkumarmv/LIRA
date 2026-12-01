package com.lira.dto;

public record AssistantResponse(
        String answer,
        boolean groundedInLiraData,
        boolean fallbackUsed,
        String disclaimer
) {
}
