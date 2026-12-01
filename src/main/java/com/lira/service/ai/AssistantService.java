package com.lira.service.ai;

import com.lira.dto.AssistantResponse;
import com.lira.entity.*;
import com.lira.repository.AiConversationRepository;
import com.lira.service.StudentService;
import com.lira.service.assessment.AssessmentService;
import com.lira.service.recommendation.RecommendationService;
import com.lira.strategy.AiAssistantClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.stream.Collectors;

@Service
public class AssistantService {

    private static final String SYSTEM_INSTRUCTION = """
            You are LiRa Assistant, an educational guidance assistant for the LiRa platform.
            Rules you must strictly follow:
            1. Only explain LiRa's deterministic recommendations, assessment results, and registration steps.
            2. NEVER calculate or override official eligibility, cutoff comparisons, or admission outcomes.
            3. NEVER invent fees, cutoffs, deadlines, or seat counts. If data is missing, state that clearly.
            4. Distinguish verified LiRa data from general admission guidance.
            5. Keep responses concise, calm, and helpful.""";

    private final StudentService studentService;
    private final AssessmentService assessmentService;
    private final RecommendationService recommendationService;
    private final AiConversationRepository conversationRepository;
    private final AiAssistantClient aiClient;

    public AssistantService(StudentService studentService,
                            AssessmentService assessmentService,
                            RecommendationService recommendationService,
                            AiConversationRepository conversationRepository,
                            AiAssistantClient aiClient) {
        this.studentService = studentService;
        this.assessmentService = assessmentService;
        this.recommendationService = recommendationService;
        this.conversationRepository = conversationRepository;
        this.aiClient = aiClient;
    }

    @Transactional
    public AssistantResponse askAssistant(String email, String question) {
        StudentProfile profile = studentService.getProfileByEmail(email);
        if (!profile.getUser().isAiConsentAccepted()) {
            return new AssistantResponse(
                    "AI assistant consent is currently disabled in your Account Settings. "
                            + "Enable AI assistance consent in Account Settings or My Profile to ask Gemini-backed questions.",
                    false,
                    true,
                    "No personal data was sent to Gemini."
            );
        }

        String context = buildMinimizedContext(email, profile);
        AiAssistantClient.AiReply reply = aiClient.ask(SYSTEM_INSTRUCTION, context, question);

        AiConversation convo = conversationRepository.findTopByStudentIdOrderByCreatedAtDesc(profile.getId())
                .orElseGet(() -> conversationRepository.save(new AiConversation(profile)));
        convo.addMessage("USER", question);
        convo.addMessage("ASSISTANT", reply.text());
        conversationRepository.save(convo);

        return new AssistantResponse(
                reply.text(),
                true,
                reply.fallbackUsed(),
                "LiRa Assistant provides plain-language explanations only. Official eligibility and cutoffs are determined by LiRa's ruleset and respective admission authorities."
        );
    }

    @Transactional(readOnly = true)
    public AiConversation getLatestConversation(String email) {
        StudentProfile profile = studentService.getProfileByEmail(email);
        return conversationRepository.findTopByStudentIdOrderByCreatedAtDesc(profile.getId()).orElse(null);
    }

    private String buildMinimizedContext(String email, StudentProfile profile) {
        StringBuilder sb = new StringBuilder();
        // Minimize PII: do NOT send email, phone, DOB, or document IDs
        sb.append("Category/Quota: ").append(profile.getCategoryQuota()).append("\n");
        sb.append("Admission Route: ").append(profile.getPreferredAdmissionRoute()).append("\n");

        AssessmentResult result = assessmentService.getLatestResult(email);
        if (result != null) {
            sb.append("Latest Assessment Score: ").append(result.getPercentage()).append("%\n");
            sb.append("Strengths: ").append(result.getStrengthsSummary()).append("\n");
        } else {
            sb.append("Assessment Status: Not yet completed.\n");
        }

        Recommendation rec = recommendationService.getLatestRecommendation(email);
        if (rec != null && !rec.getItems().isEmpty()) {
            String topItems = rec.getItems().stream().limit(4)
                    .map(i -> String.format("- %s (%s): Eligibility=%s, Alignment=%s, Suitability=%.1f, Cutoff=%s",
                            i.getCourse().getName(),
                            i.getCourse().getCollege().getName(),
                            i.getEligibilityStatus().getLabel(),
                            i.getStrengthAlignment().getLabel(),
                            i.getSuitabilityScore(),
                            i.getCutoffComparison().getLabel()))
                    .collect(Collectors.joining("\n"));
            sb.append("Top LiRa Recommendations (Ruleset ").append(rec.getRulesetVersion()).append("):\n")
                    .append(topItems).append("\n");
        } else {
            sb.append("Recommendations: Not generated yet.\n");
        }
        return sb.toString();
    }
}
