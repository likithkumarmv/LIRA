package com.lira.config;

import com.lira.entity.*;
import com.lira.enums.InstitutionType;
import com.lira.enums.ScoreType;
import com.lira.repository.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;

/**
 * Seeds baseline domains, colleges, courses, assessments, historical cutoffs,
 * and demo accounts for immediate verification when the database is empty.
 */
@Component
public class DataSeeder implements CommandLineRunner {

    private final UserRepository userRepository;
    private final StudentProfileRepository studentProfileRepository;
    private final ShortlistRepository shortlistRepository;
    private final DomainRepository domainRepository;
    private final CollegeRepository collegeRepository;
    private final CourseRepository courseRepository;
    private final AssessmentRepository assessmentRepository;
    private final CutoffDatasetRepository cutoffDatasetRepository;
    private final CutoffRecordRepository cutoffRecordRepository;
    private final PasswordEncoder passwordEncoder;

    public DataSeeder(UserRepository userRepository,
                      StudentProfileRepository studentProfileRepository,
                      ShortlistRepository shortlistRepository,
                      DomainRepository domainRepository,
                      CollegeRepository collegeRepository,
                      CourseRepository courseRepository,
                      AssessmentRepository assessmentRepository,
                      CutoffDatasetRepository cutoffDatasetRepository,
                      CutoffRecordRepository cutoffRecordRepository,
                      PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.studentProfileRepository = studentProfileRepository;
        this.shortlistRepository = shortlistRepository;
        this.domainRepository = domainRepository;
        this.collegeRepository = collegeRepository;
        this.courseRepository = courseRepository;
        this.assessmentRepository = assessmentRepository;
        this.cutoffDatasetRepository = cutoffDatasetRepository;
        this.cutoffRecordRepository = cutoffRecordRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() > 0) {
            return;
        }

        // 1. Seed Users (Admin, Counsellor, Demo Student)
        Admin admin = userRepository.save(new Admin(
                "admin@lira.edu", passwordEncoder.encode("Admin@123"), "Dr. Meera Nair (Admin)"));
        admin.setConsentAccepted(true);
        userRepository.save(admin);

        Counsellor counsellor = userRepository.save(new Counsellor(
                "counsellor@lira.edu", passwordEncoder.encode("Counsellor@123"), "Rohan Kulkarni (Counsellor)"));
        counsellor.setConsentAccepted(true);
        userRepository.save(counsellor);

        Student demoStudent = new Student(
                "student@lira.edu", passwordEncoder.encode("Student@123"), "Ananya Sharma");
        demoStudent.setConsentAccepted(true);
        demoStudent.setAiConsentAccepted(true);
        userRepository.save(demoStudent);

        StudentProfile profile = new StudentProfile(demoStudent);
        profile.setCity("Bengaluru");
        profile.setState("Karnataka");
        profile.setCategoryQuota("GENERAL");
        profile.setPreferredAdmissionRoute("UG_ENGINEERING");
        profile.setCareerInterests("Computer Science, Data Science, Electronics");
        profile.setPrivacyNoticeVersion("v2.0-2026");
        studentProfileRepository.save(profile);
        shortlistRepository.save(new Shortlist(profile));

        // 2. Seed Domains
        Domain cs = domainRepository.save(new Domain("CS", "Computer Science & AI",
                "Software engineering, algorithms, data systems, and artificial intelligence.",
                "Mathematics, Physics, Computer Science"));
        Domain ece = domainRepository.save(new Domain("ECE", "Electronics & Embedded Systems",
                "Digital circuits, VLSI, signal processing, and communication networks.",
                "Mathematics, Physics"));
        Domain mech = domainRepository.save(new Domain("MECH", "Mechanical & Robotics",
                "Thermodynamics, CAD/CAM, manufacturing, and robotics.",
                "Mathematics, Physics, Chemistry"));
        Domain mgmt = domainRepository.save(new Domain("MGMT", "Business & Analytics",
                "Quantitative management, economics, and business analytics.",
                "Mathematics, Economics, Accountancy"));

        // 3. Seed Colleges
        LocalDate verified = LocalDate.of(2026, 10, 15);
        College nitk = collegeRepository.save(new College(
                "NITK-SUR", "National Institute of Technology Karnataka", "Surathkal",
                "Mangaluru", "Karnataka", InstitutionType.GOVERNMENT, "JoSAA / CSAB",
                "https://www.nitk.ac.in", "JoSAA Official Portal 2026", verified));
        College rvce = collegeRepository.save(new College(
                "RVCE-BLR", "RV College of Engineering", "Mysore Road",
                "Bengaluru", "Karnataka", InstitutionType.AUTONOMOUS, "KEA KCET / COMEDK",
                "https://www.rvce.edu.in", "KEA / RVCE Prospectus 2026", verified));
        College bmsce = collegeRepository.save(new College(
                "BMSCE-BLR", "BMS College of Engineering", "Basavanagudi",
                "Bengaluru", "Karnataka", InstitutionType.AUTONOMOUS, "KEA KCET / COMEDK",
                "https://www.bmsce.ac.in", "KEA / BMSCE Official 2026", verified));
        College iimbBba = collegeRepository.save(new College(
                "CHRIST-BLR", "Christ University", "Central Campus",
                "Bengaluru", "Karnataka", InstitutionType.DEEMED, "University Entrance",
                "https://christuniversity.in", "Christ Admissions 2026", verified));

        // 4. Seed Courses
        Course nitkCse = courseRepository.save(new Course(
                nitk, cs, "CSE-BTECH", "B.Tech Computer Science and Engineering", "Undergraduate",
                "UG_ENGINEERING", 75.0, "Physics, Chemistry, Mathematics", 168000, true,
                "https://www.nitk.ac.in/departments/cse", verified));
        Course rvceCse = courseRepository.save(new Course(
                rvce, cs, "CSE-BE", "B.E. Computer Science and Engineering", "Undergraduate",
                "UG_ENGINEERING", 60.0, "Physics, Mathematics", 115000, true,
                "https://www.rvce.edu.in/cs-department", verified));
        Course rvceEce = courseRepository.save(new Course(
                rvce, ece, "ECE-BE", "B.E. Electronics and Communication", "Undergraduate",
                "UG_ENGINEERING", 55.0, "Physics, Mathematics", 115000, true,
                "https://www.rvce.edu.in/ec-department", verified));
        Course bmsMech = courseRepository.save(new Course(
                bmsce, mech, "MECH-BE", "B.E. Mechanical Engineering", "Undergraduate",
                "UG_ENGINEERING", 50.0, "Physics, Mathematics", 112000, true,
                "https://www.bmsce.ac.in/home/Mechanical-Engineering-About", verified));
        Course christBba = courseRepository.save(new Course(
                iimbBba, mgmt, "BBA-ANA", "BBA Business Analytics", "Undergraduate",
                "UG_MANAGEMENT", 55.0, "Mathematics", 195000, true,
                "https://christuniversity.in", verified));

        // 5. Seed Assessment & Questions
        Assessment assessment = new Assessment(
                "LiRa Core Aptitude & Domain Readiness Test",
                "Measures analytical reasoning, computing aptitude, electronics fundamentals, mechanical spatial reasoning, and quantitative business sense.",
                "v2.0", 20);
        assessment.addQuestion(new Question(cs, "Computing & Logic",
                "A binary search on a sorted array of 1,024 elements takes at most how many comparisons?",
                "10", "11", "512", "1024", "B", 2, 1));
        assessment.addQuestion(new Question(cs, "Computing & Logic",
                "Which data structure operates strictly in First-In, First-Out (FIFO) order?",
                "Stack", "Queue", "Binary Heap", "Hash Table", "B", 2, 2));
        assessment.addQuestion(new Question(ece, "Electronics & Circuits",
                "If a 12 V source drives a 4-ohm resistor, what is the steady current?",
                "2 A", "3 A", "4 A", "48 A", "B", 2, 3));
        assessment.addQuestion(new Question(ece, "Electronics & Circuits",
                "Which logic gate outputs HIGH only when both inputs are HIGH?",
                "OR", "XOR", "AND", "NAND", "C", 2, 4));
        assessment.addQuestion(new Question(mech, "Mechanics & Spatial",
                "If gear A (20 teeth) drives gear B (40 teeth), how many turns does A make for 1 full turn of B?",
                "0.5 turns", "1 turn", "2 turns", "4 turns", "C", 2, 5));
        assessment.addQuestion(new Question(mgmt, "Quantitative & Business",
                "A product priced at 800 is discounted by 15%. What is the sale price?",
                "680", "700", "720", "660", "A", 2, 6));
        assessmentRepository.save(assessment);

        // 6. Seed Historical Cutoff Dataset
        CutoffDataset dataset = cutoffDatasetRepository.save(new CutoffDataset(
                "2025-BASELINE-V1", "KEA / JoSAA", 2025, "Verified Official 2025 Closing Records", admin));
        cutoffRecordRepository.save(new CutoffRecord(dataset, 2025, "JoSAA", "Round 1",
                nitk, nitkCse, "GENERAL", ScoreType.PERCENTAGE, 95.0, "JoSAA 2025 Closing Archive"));
        cutoffRecordRepository.save(new CutoffRecord(dataset, 2025, "KEA KCET", "Round 2",
                rvce, rvceCse, "GENERAL", ScoreType.PERCENTAGE, 88.0, "KEA 2025 Closing Archive"));
        cutoffRecordRepository.save(new CutoffRecord(dataset, 2025, "KEA KCET", "Round 2",
                rvce, rvceEce, "GENERAL", ScoreType.PERCENTAGE, 82.0, "KEA 2025 Closing Archive"));
        cutoffRecordRepository.save(new CutoffRecord(dataset, 2025, "KEA KCET", "Round 2",
                bmsce, bmsMech, "GENERAL", ScoreType.PERCENTAGE, 68.0, "KEA 2025 Closing Archive"));
        cutoffRecordRepository.save(new CutoffRecord(dataset, 2025, "University Entrance", "Round 1",
                iimbBba, christBba, "GENERAL", ScoreType.PERCENTAGE, 78.0, "Christ 2025 Closing Archive"));
    }
}
