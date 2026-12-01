package com.lira.entity;

import com.lira.enums.UserRole;
import jakarta.persistence.DiscriminatorValue;
import jakarta.persistence.Entity;

@Entity
@DiscriminatorValue("STUDENT")
public class Student extends User {

    protected Student() {
    }

    public Student(String email, String passwordHash, String fullName) {
        super(email, passwordHash, fullName);
    }

    @Override
    public UserRole getRole() {
        return UserRole.STUDENT;
    }
}
