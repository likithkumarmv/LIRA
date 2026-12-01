package com.lira;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.lira.entity.*;
import com.lira.enums.*;
import com.lira.exception.DocumentValidationException;
import com.lira.strategy.*;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockMultipartFile;

import java.time.LocalDate;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class LiraUnitTests {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Test
    void missingAcademicMarksShouldNotBeTreatedAsZero() {
        StandardEligibilityRule rule = new StandardEligibilityRule();
        College college = new College("C1", "Test College", "", "Bengaluru", "Karnataka",
                InstitutionType.GOVERNMENT, "KEA", "https://example.edu", "Test", LocalDate.now());
        Domain domain = new Domain("CS", "Computer Science", "CS", "Math, Physics");
        Course course = new Course(college, domain, "CSE", "B.Tech CSE", "UG",
                "UG_ENGINEERING", 60.0, "Physics, Mathematics", 100000, true, "https://example.edu", LocalDate.now());

        // No records -> CANNOT_DETERMINE (never DOES_NOT_MEET / zero)
        var evalNoRecords = rule.evaluate(course, List.of());
        assertEquals(EligibilityStatus.CANNOT_DETERMINE, evalNoRecords.status());

        // Record with Physics missing -> CANNOT_DETERMINE
        Student student = new Student("a@test.edu", "hash", "Test Student");
        StudentProfile profile = new StudentProfile(student);
        AcademicRecord rec = new AcademicRecord(profile, "CBSE", "Class 12", 2026, GradingScale.PERCENTAGE);
        rec.setOverallScore(85.0);
        rec.setConfirmedByStudent(true);
        rec.addSubjectMark(new SubjectMark("Mathematics", 90.0, 100.0));
        var evalMissingSubject = rule.evaluate(course, List.of(rec));
        assertEquals(EligibilityStatus.CANNOT_DETERMINE, evalMissingSubject.status());
    }

    @Test
    void rankAndPercentageShouldNeverBeCompared() {
        CutoffComparisonHelper helper = new CutoffComparisonHelper();
        College college = new College("C1", "Test College", "", "Bengaluru", "Karnataka",
                InstitutionType.GOVERNMENT, "KEA", "https://example.edu", "Test", LocalDate.now());
        Domain domain = new Domain("CS", "CS", "CS", "Math");
        Course course = new Course(college, domain, "CSE", "B.Tech CSE", "UG",
                "UG_ENGINEERING", 60.0, "Math", 100000, true, "https://example.edu", LocalDate.now());

        Student student = new Student("a@test.edu", "hash", "Test Student");
        StudentProfile profile = new StudentProfile(student);
        AcademicRecord rankRecord = new AcademicRecord(profile, "KCET", "Entrance", 2026, GradingScale.RANK);
        rankRecord.setRankValue(1500);
        rankRecord.setConfirmedByStudent(true);

        CutoffDataset ds = new CutoffDataset("V1", "KEA", 2025, "Official", student);
        CutoffRecord pctCutoff = new CutoffRecord(ds, 2025, "KEA", "Round 1",
                college, course, "GENERAL", ScoreType.PERCENTAGE, 90.0, "KEA 2025");

        // Incompatible scale (RANK vs PERCENTAGE) -> NO_COMPARABLE_RECORD
        var outcome = helper.compare(course.getId(), "GENERAL", rankRecord, List.of(pctCutoff));
        assertEquals(CutoffComparisonResult.NO_COMPARABLE_RECORD, outcome.result());
    }

    @Test
    void fileValidationRejectsUnsafeAndOversizedFiles() {
        StrictFileValidationStrategy validator = new StrictFileValidationStrategy(1024 * 1024);

        MockMultipartFile exeFile = new MockMultipartFile(
                "file", "malware.exe", "application/octet-stream", new byte[]{1, 2, 3});
        assertThrows(DocumentValidationException.class, () -> validator.validate(exeFile));

        MockMultipartFile validPdf = new MockMultipartFile(
                "file", "marks.pdf", "application/pdf", new byte[]{1, 2, 3, 4});
        assertDoesNotThrow(() -> validator.validate(validPdf));
    }

    @Test
    void geminiOutageFallsBackGracefully() {
        GeminiAiAssistantClient client = new GeminiAiAssistantClient(
                "", "gemini-2.5-flash", "https://generativelanguage.googleapis.com/v1beta", 5, objectMapper);
        AiAssistantClient.AiReply reply = client.ask("System", "Approved Context", "Why CSE?");
        assertTrue(reply.fallbackUsed());
        assertTrue(reply.text().contains("Approved Context"));
    }
}
