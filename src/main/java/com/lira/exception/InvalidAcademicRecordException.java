package com.lira.exception;

import org.springframework.http.HttpStatus;

public class InvalidAcademicRecordException extends LiraDomainException {
    public InvalidAcademicRecordException(String message) {
        super(message, HttpStatus.BAD_REQUEST, "INVALID_ACADEMIC_RECORD");
    }
}
