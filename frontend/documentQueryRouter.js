/*
 * Routes messages to document retrieval only when the user refers to an
 * uploaded document or asks a context-dependent follow-up about its evidence.
 *
 * A document being active in a chat is not, by itself, a reason to send every
 * later question to document retrieval.
 */
(function (root) {
    const DOCUMENT_REFERENCE_PATTERNS = [
        /\b(?:according to|based on|from|inside|within|in)\s+(?:the\s+)?(?:(?:uploaded|attached)\s+)?(?:document|pdf|file|report|paper)s?\b/i,
        /\b(?:this|that|these|those|the|uploaded|attached|the uploaded|the attached)\s+(?:document|pdf|file|report|paper)s?\b/i,
        /\b(?:document|pdf|file|report|paper)s?\s+(?:above|attached|uploaded)\b/i,
        /\bpage\s+\d+\b/i,
        /\b(?:the|this|that)\s+(?:chart|table|figure|graph)\b/i,
        /\b(?:summari[sz]e|extract|analy[sz]e)\s+(?:this|the|these|both|the uploaded|the attached)\s+(?:document|pdf|file|report|paper)s?\b/i
    ];

    const STANDALONE_TOPIC_PATTERNS = [
        /^(?:the\s+)?role\s+of\b/i,
        /^(?:what|who)\s+(?:is|are)\s+(?:a|an)\s+[\w-]+/i,
        /^(?:what|who)\s+(?:is|are)\s+(?!the\b|this\b|that\b|its\b|their\b|these\b|those\b)[a-z][\w-]*/i,
        /^what\s+(?:is|are)\s+the\s+(?:current|latest|meaning|definition|concept|purpose|function|role|importance|impact|benefit|advantage|disadvantage)\b/i,
        /^(?:define|definition of|meaning of|overview of|introduction to|benefits of|advantages of|disadvantages of|impact of|importance of)\b/i,
        /^(?:how to|how does|how do|how is|how are|why does|why do)\s+(?!this\b|that\b|it\b|these\b|those\b)[a-z][\w-]*/i,
        /^difference between\s+(?!these\b|those\b|them\b|the two\b)[\w-]+/i,
        /^compare\s+[\w-].*\b(?:and|vs\.?|versus)\b/i,
        /^(?:explain|describe|discuss|tell me about)\s+(?!in detail\b|further\b|this\b|that\b|it\b|the\s+(?:document|report|file|pdf)\b)[a-z][\w-]*/i,
        /^explain\s+the\s+(?:role|meaning|definition|concept|purpose|function|importance|impact)\s+of\b/i
    ];

    const CONTEXTUAL_FOLLOW_UP_PATTERNS = [
        /^(?:and|also|but|then|what about|how about|why|how|which|can you|could you|please|elaborate|expand|continue|give me more|tell me more|more details|more examples)\b/i,
        /\b(?:it|its|they|them|this|that|these|those|above|mentioned|reported|stated|shown|therein)\b/i,
        /^(?:what|which)\s+(?:are|were)\s+(?:the\s+)?(?:key|main|major|primary|biggest)\s+(?:risks?|findings?|conclusions?|points?|recommendations?|metrics?|figures?|limitations?)\b/i,
        /^(?:what|which|how much|how many)\s+(?:is|are|was|were)?\s*(?:the\s+)?(?:revenue|sales|profit|net\s+income|net\s+profit|ebitda|margin|cash\s+flow|debt|assets|expenses|costs?|risks?|growth|performance|returns?|valuation|dividend|interest\s+rate|capital|liquidity|market\s+share|ratio|turnover)\b/i,
        /^(?:what|how much|how many)\b.*\b(?:in|for|during)\s+(?:q[1-4]|fy\s?\d{2,4}|20\d{2})\b/i,
        /^(?:explain|describe|discuss|list|summari[sz]e)\s+(?:the\s+)?(?:key|main|major|primary|biggest)\s+(?:risks?|findings?|conclusions?|points?|recommendations?|metrics?|figures?|limitations?)\b/i,
        /^(?:what|which)\s+(?:does|did)\s+(?:it|the\s+document|the\s+report|the\s+file|the\s+pdf)\s+(?:say|mention|state|show)\b/i,
        /^(?:summari[sz]e|analy[sz]e|extract|explain|describe)\s+(?:this|that|it)\b/i
    ];

    const DOCUMENT_ANSWER_PATTERNS = [
        /document evidence\s*:/i,
        /evidence-based/i,
        /according to the document/i,
        /pages referenced\s*:/i,
        /\[page\s+\d+\]/i
    ];

    function isDocumentQuery(query, previousAssistantText = "") {
        const normalizedQuery = String(query || "").trim();
        if (!normalizedQuery) return false;

        // Explicit document references always take the document-analysis path.
        if (DOCUMENT_REFERENCE_PATTERNS.some(pattern => pattern.test(normalizedQuery))) {
            return true;
        }

        // Follow-up routing is available only after a response that was actually
        // grounded in an uploaded document, not merely because a file is active.
        const previousWasDocumentAnswer = DOCUMENT_ANSWER_PATTERNS.some(
            pattern => pattern.test(String(previousAssistantText || ""))
        );
        if (!previousWasDocumentAnswer) return false;

        // Complete, self-contained topics should use general research, even when
        // the conversation still has an active document attached.
        if (STANDALONE_TOPIC_PATTERNS.some(pattern => pattern.test(normalizedQuery))) {
            return false;
        }

        // Only context-dependent fragments/questions inherit the document context.
        return CONTEXTUAL_FOLLOW_UP_PATTERNS.some(
            pattern => pattern.test(normalizedQuery)
        );
    }

    const api = { isDocumentQuery };

    if (typeof module !== "undefined" && module.exports) {
        module.exports = api;
    } else {
        root.IriumDocumentQueryRouter = api;
    }
})(typeof window !== "undefined" ? window : globalThis);
