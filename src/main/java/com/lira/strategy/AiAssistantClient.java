package com.lira.strategy;

public interface AiAssistantClient {
    AiReply ask(String systemInstruction, String groundedContext, String userQuestion);

    record AiReply(String text, boolean fallbackUsed) {}
}
