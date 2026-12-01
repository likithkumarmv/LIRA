package com.lira.exception;

import org.springframework.http.HttpStatus;

public class StudentNotFoundException extends LiraDomainException {
    public StudentNotFoundException(String message) {
        super(message, HttpStatus.NOT_FOUND, "STUDENT_NOT_FOUND");
    }
}
