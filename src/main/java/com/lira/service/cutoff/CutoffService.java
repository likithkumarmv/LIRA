package com.lira.service.cutoff;

import com.lira.audit.AuditService;
import com.lira.dto.CutoffComparisonView;
import com.lira.dto.CutoffImportReport;
import com.lira.entity.*;
import com.lira.enums.ScoreType;
import com.lira.exception.CutoffDataValidationException;
import com.lira.repository.*;
import com.lira.service.StudentService;
import com.lira.strategy.CutoffComparisonHelper;
import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVParser;
import org.apache.commons.csv.CSVRecord;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

@Service
public class CutoffService {

    private final CutoffDatasetRepository datasetRepository;
    private final CutoffRecordRepository recordRepository;
    private final CourseRepository courseRepository;
    private final UserRepository userRepository;
    private final StudentService studentService;
    private final CutoffComparisonHelper comparisonHelper;
    private final AuditService auditService;

    public CutoffService(CutoffDatasetRepository datasetRepository,
                         CutoffRecordRepository recordRepository,
                         CourseRepository courseRepository,
                         UserRepository userRepository,
                         StudentService studentService,
                         CutoffComparisonHelper comparisonHelper,
                         AuditService auditService) {
        this.datasetRepository = datasetRepository;
        this.recordRepository = recordRepository;
        this.courseRepository = courseRepository;
        this.userRepository = userRepository;
        this.studentService = studentService;
        this.comparisonHelper = comparisonHelper;
        this.auditService = auditService;
    }

    @Transactional(readOnly = true)
    public List<CutoffRecord> listActiveCutoffs() {
        return recordRepository.findByDatasetActiveTrueOrderByCutoffYearDesc();
    }

    @Transactional(readOnly = true)
    public List<CutoffComparisonView> compareForStudent(String email) {
        StudentProfile student = studentService.getProfileByEmail(email);
        List<AcademicRecord> records = studentService.getAcademicRecords(student);
        AcademicRecord confirmed = records.stream().filter(AcademicRecord::isConfirmedByStudent).findFirst().orElse(null);
        List<CutoffRecord> activeCutoffs = listActiveCutoffs();

        List<Course> courses = courseRepository.findAll();
        List<CutoffComparisonView> views = new ArrayList<>();
        for (Course course : courses) {
            CutoffComparisonHelper.ComparisonOutcome outcome = comparisonHelper.compare(
                    course.getId(), student.getCategoryQuota(), confirmed, activeCutoffs);
            if (outcome.matchedRecord() != null) {
                CutoffRecord r = outcome.matchedRecord();
                Double studentVal = confirmed != null
                        ? (r.getScoreType() == ScoreType.RANK
                        ? (confirmed.getRankValue() != null ? confirmed.getRankValue().doubleValue() : null)
                        : (r.getScoreType() == ScoreType.PERCENTAGE ? confirmed.normalizedPercentage() : confirmed.getOverallScore()))
                        : null;
                views.add(new CutoffComparisonView(
                        r.getCollege().getName(),
                        r.getCourse().getName(),
                        r.getCutoffYear(),
                        r.getRoundName(),
                        r.getCategoryQuota(),
                        r.getScoreType(),
                        r.getCutoffValue(),
                        studentVal,
                        outcome.result(),
                        r.getSourceReference(),
                        CutoffComparisonHelper.HISTORICAL_DISCLAIMER
                ));
            }
        }
        return views;
    }

    @Transactional
    public CutoffImportReport importCsv(String adminEmail, String versionLabel, String authority,
                                        int academicYear, String sourceName, InputStream csvStream) {
        if (datasetRepository.findByVersionLabel(versionLabel).isPresent()) {
            throw new CutoffDataValidationException("Dataset version '" + versionLabel + "' already exists.");
        }
        User admin = userRepository.findByEmailIgnoreCase(adminEmail).orElse(null);
        CutoffDataset dataset = datasetRepository.save(
                new CutoffDataset(versionLabel, authority, academicYear, sourceName, admin)
        );

        List<String> errors = new ArrayList<>();
        int total = 0;
        int imported = 0;

        try (CSVParser parser = CSVFormat.DEFAULT.builder()
                .setHeader()
                .setSkipHeaderRecord(true)
                .setTrim(true)
                .build()
                .parse(new InputStreamReader(csvStream, StandardCharsets.UTF_8))) {

            for (CSVRecord row : parser) {
                total++;
                try {
                    int year = Integer.parseInt(row.get("cutoff_year"));
                    String round = row.get("round_name");
                    String collegeCode = row.get("college_code");
                    String courseCode = row.get("course_code");
                    String category = row.get("category_quota").toUpperCase();
                    ScoreType scoreType = ScoreType.valueOf(row.get("score_type").toUpperCase());
                    double cutoffVal = Double.parseDouble(row.get("cutoff_value"));
                    String sourceRef = row.get("source_reference");

                    Course course = courseRepository.findByCollegeCodeIgnoreCaseAndCodeIgnoreCase(collegeCode, courseCode)
                            .orElseThrow(() -> new CutoffDataValidationException(
                                    "Unknown college/course: " + collegeCode + "/" + courseCode));

                    recordRepository.save(new CutoffRecord(
                            dataset, year, authority, round, course.getCollege(), course,
                            category, scoreType, cutoffVal, sourceRef
                    ));
                    imported++;
                } catch (Exception e) {
                    errors.add("Row " + total + ": " + e.getMessage());
                }
            }
        } catch (IOException e) {
            throw new CutoffDataValidationException("Failed to parse CSV file: " + e.getMessage());
        }

        auditService.record(adminEmail, "ADMIN", "IMPORT_CUTOFF_DATASET", "CutoffDataset",
                dataset.getId().toString(), "Version " + versionLabel + " imported=" + imported + " rejected=" + errors.size());

        return new CutoffImportReport(versionLabel, total, imported, errors.size(), errors);
    }

    public String csvTemplate() {
        return "cutoff_year,round_name,college_code,course_code,category_quota,score_type,cutoff_value,source_reference\n"
                + "2025,Round 1,NITK-SUR,CSE-BTECH,GENERAL,PERCENTAGE,94.5,KCET/JoSAA Official Closing 2025\n";
    }
}
