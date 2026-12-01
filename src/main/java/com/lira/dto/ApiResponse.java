package com.lira.dto;

import java.time.Instant;
import java.util.UUID;

public record ApiResponse<T>(
        boolean success,
        String message,
        String errorCode,
        T data,
        String correlationId,
        Instant timestamp
) {
    public static <T> ApiResponse<T> ok(T data, String message) {
        return new ApiResponse<>(true, message, null, data, UUID.randomUUID().toString(), Instant.now());
    }

    public static <T> ApiResponse<T> error(String errorCode, String message) {
        return new ApiResponse<>(false, message, errorCode, null, UUID.randomUUID().toString(), Instant.now());
    }
}
