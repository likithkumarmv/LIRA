package com.lira.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record AssistantRequest(
        @NotBlank(message = "Question cannot be empty")
        @Size(max = 1000)
        String question
) {
}
